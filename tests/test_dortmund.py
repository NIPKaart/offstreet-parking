"""Protect Dortmund's local catalog and keep stale readings out of delivery."""

import asyncio
import json
import unittest
from dataclasses import replace
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from mobidrom import ParkingFeed

from app.cities.germany.dortmund import GARAGES, Municipality
from app.cities.germany.nrw import ReviewedGarages
from app.datasets import DATASETS
from app.records import SourceError
from examples.dortmund import DATASET, export_catalog
from examples.nrw import read_snapshot

FILE = Path(__file__).parent / "fixtures/nrw/dortmund/20261230T010622Z.json"


class DortmundTests(unittest.TestCase):
    """Replay the municipal distribution, never the multi-provider bundle."""

    def setUp(self) -> None:
        """Read the real response with its retrieval time."""
        self.snapshot = read_snapshot(
            FILE, GARAGES.feed, datetime.fromisoformat(FILE.stem)
        )

    def test_catalog(self) -> None:
        """Preserve the exact source identities with independently reviewed types."""
        self.assertNotIn(DATASET.code, {d.code for d in DATASETS.values()})
        self.assertFalse(DATASET.observations_enabled)
        with TemporaryDirectory() as tmp:
            output = Path(tmp) / "catalog.json"
            self.assertEqual(asyncio.run(export_catalog(output, FILE)), 13)
            catalog = json.loads(output.read_bytes())
            self.assertEqual(list(output.parent.iterdir()), [output])
        self.assertEqual(catalog["format"], "nipkaart-offstreet-catalog-3")
        self.assertEqual(catalog["source_count"], 13)
        self.assertTrue(catalog["complete"])
        source = catalog["source"]
        self.assertEqual(source["area"]["municipality"]["code"], "05913000")
        self.assertEqual(source["licence"], "DL-DE-ZERO-2.0")
        self.assertTrue(source["source_url"].endswith("/parkpltaeze-dortmund.json"))
        rows = {r["external_id"]: r for r in catalog["records"]}
        self.assertEqual(set(rows), GARAGES.expected.keys())
        self.assertEqual(
            rows["parking-dortmund-101052"]["geometry"]["coordinates"],
            [7.46717, 51.510227],
        )
        self.assertNotIn("parking-dortmund-101095", rows)
        for row in rows.values():
            self.assertEqual(row["facility_type"], "garage")
            self.assertEqual(
                set(row),
                {"external_id", "geometry", "name", "source_name", "facility_type"},
            )
        with self.assertRaisesRegex(SourceError, "not verified"):
            asyncio.run(Municipality(self.snapshot).observe())

    def test_other_is_not_a_generic_garage(self) -> None:
        """Keep the original carPark check on all ordinary NRW selections."""
        standard = ReviewedGarages(
            GARAGES.feed, GARAGES.bounds, GARAGES.expected, GARAGES.excluded
        )
        with self.assertRaisesRegex(SourceError, "changed type"):
            standard.select(self.snapshot)
        with self.assertRaisesRegex(SourceError, "expected source"):
            GARAGES.select(
                replace(self.snapshot, resource_url=ParkingFeed.PARKING_NRW.value)
            )

    def test_invalid_fetch(self) -> None:
        """Keep the last catalog on partial, replaced or moved identities."""
        sites = self.snapshot.sites
        self.assertEqual(len(sites), 20)
        first = GARAGES.select(self.snapshot)[0]
        responses = [
            tuple(s for s in sites if s.id != first.id),
            tuple(s for s in sites if s.id != "parking-dortmund-101095"),
            (*sites, first),
        ]
        mutations = (
            replace(first, id="parking-dortmund-new"),
            replace(first, name="Other"),
            replace(first, type="carPark"),
            replace(first, longitude=first.longitude + 0.001),
            replace(first, location_descriptor="Other"),
        )
        responses.extend(
            tuple(updated if s == first else s for s in sites) for updated in mutations
        )
        with TemporaryDirectory() as tmp:
            output = Path(tmp) / "catalog.json"
            asyncio.run(export_catalog(output, FILE))
            previous = output.read_bytes()
            for changed in responses:
                with (
                    patch(
                        "mobidrom.MOBIDROM.parking_collection",
                        return_value=replace(self.snapshot, sites=changed),
                    ) as fetch,
                    self.assertRaises(SourceError),
                ):
                    asyncio.run(export_catalog(output))
                fetch.assert_awaited_once_with(ParkingFeed.PARKING_DORTMUND)
                self.assertEqual(output.read_bytes(), previous)
