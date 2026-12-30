"""Protect Bielefeld's local catalog and keep stale readings out of delivery."""

import asyncio
import json
import unittest
from dataclasses import replace
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from mobidrom import ParkingFeed

from app.adapters.germany.bielefeld import SELECTION, Municipality
from app.datasets import DATASETS
from app.providers.mobidrom import read_snapshot
from app.records import SourceError
from examples.bielefeld import DATASET, export_catalog
from tests.samples import PUBLICATIONS

FILE = PUBLICATIONS[SELECTION.feed]


class BielefeldTests(unittest.TestCase):
    """Replay the municipal distribution, never the multi-provider bundle."""

    def setUp(self) -> None:
        """Read the real response with its retrieval time."""
        self.snapshot = read_snapshot(
            FILE, SELECTION.feed, datetime.fromisoformat(FILE.stem)
        )

    def test_catalog(self) -> None:
        """Preserve the exact source identities with independently reviewed types."""
        self.assertIs(DATASET, DATASETS["de-bielefeld-garages"])
        self.assertFalse(DATASET.catalog_enabled)
        self.assertFalse(DATASET.observations_enabled)
        with TemporaryDirectory() as tmp:
            output = Path(tmp) / "catalog.json"
            self.assertEqual(asyncio.run(export_catalog(output, FILE)), 16)
            catalog = json.loads(output.read_bytes())
            self.assertEqual(list(output.parent.iterdir()), [output])
        self.assertEqual(catalog["format"], "nipkaart-offstreet-catalog-3")
        self.assertEqual(catalog["source_count"], 16)
        self.assertTrue(catalog["complete"])
        source = catalog["source"]
        self.assertEqual(source["area"]["municipality"]["code"], "05711000")
        self.assertEqual(source["licence"], "CC-BY-4.0")
        self.assertTrue(source["source_url"].endswith("/parkplaetze-bielefeld.json"))
        rows = {r["external_id"]: r for r in catalog["records"]}
        self.assertEqual(
            rows["parking-parking-spaces-bielefeld-8529865201903"]["geometry"][
                "coordinates"
            ],
            [8.529861012945673, 52.0190336297982],
        )
        self.assertNotIn("parking-parking-spaces-bielefeld-8529225202193", rows)
        for row in rows.values():
            self.assertEqual(row["facility_type"], "garage")
            self.assertEqual(
                set(row),
                {"external_id", "geometry", "name", "source_name", "facility_type"},
            )
        self.assertFalse(DATASET.supports_observations)

    def test_counts_do_not_select_garages(self) -> None:
        """Keep reviewed rows without readings and ignore new unreviewed sites."""
        sites = tuple(
            replace(site, available_spaces=None) for site in self.snapshot.sites
        )
        extra = replace(sites[0], id="new", available_spaces=1)
        source = Municipality(replace(self.snapshot, sites=(*sites, extra)))
        self.assertEqual(
            asyncio.run(source.collect()).records,
            asyncio.run(Municipality(self.snapshot).collect()).records,
        )

    def test_other_is_not_a_generic_garage(self) -> None:
        """Keep the original carPark check on all ordinary NRW selections."""
        standard = replace(SELECTION, source_type="carPark")
        with self.assertRaisesRegex(SourceError, "changed type"):
            standard.select(self.snapshot)
        with self.assertRaisesRegex(SourceError, "expected source"):
            SELECTION.select(
                replace(self.snapshot, resource_url=ParkingFeed.PARKING_NRW.value)
            )

    def test_changed_metadata_reaches_core(self) -> None:
        """Pass current names and in-area display points through to catalog review."""
        first = SELECTION.select(self.snapshot)[0]
        changed = replace(first, name="Renamed", longitude=first.longitude + 0.001)
        source = DATASET.source(replace(self.snapshot, sites=(changed,)))
        result = asyncio.run(source.collect())
        self.assertEqual(result.total_count, 1)
        record = result.records[0]
        self.assertEqual(record["external_id"], first.id)
        self.assertEqual(record["name"], "Renamed")
        self.assertEqual(record["geometry"]["coordinates"][0], changed.longitude)

    def test_invalid_fetch(self) -> None:
        """Keep the last catalog on invalid data or an empty selection."""
        sites = self.snapshot.sites
        first = SELECTION.select(self.snapshot)[0]
        responses = [(), (*sites, first)]
        mutations = (
            replace(first, name=" "),
            replace(first, type="carPark"),
            replace(first, longitude=first.latitude),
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
                fetch.assert_awaited_once_with(ParkingFeed.PARKING_BIELEFELD)
                self.assertEqual(output.read_bytes(), previous)
