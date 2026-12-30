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

from app.adapters.germany.dortmund_pr import SELECTION
from app.datasets import DATASETS
from app.providers.mobidrom import read_snapshot
from app.records import SourceError
from examples.dortmund_pr import DATASET, export_catalog
from tests.samples import PUBLICATIONS

FILE = PUBLICATIONS[SELECTION.feed]


class DortmundPRTests(unittest.TestCase):
    """Replay the municipal distribution, never the multi-provider bundle."""

    def setUp(self) -> None:
        """Read the real response with its retrieval time."""
        self.snapshot = read_snapshot(
            FILE, SELECTION.feed, datetime.fromisoformat(FILE.stem)
        )

    def test_catalog(self) -> None:
        """Preserve the exact source identities with independently reviewed types."""
        self.assertIs(DATASET, DATASETS["de-dortmund-pr"])
        self.assertFalse(DATASET.catalog_enabled)
        self.assertFalse(DATASET.observations_enabled)
        with TemporaryDirectory() as tmp:
            output = Path(tmp) / "catalog.json"
            self.assertEqual(asyncio.run(export_catalog(output, FILE)), 4)
            catalog = json.loads(output.read_bytes())
            self.assertEqual(list(output.parent.iterdir()), [output])
        self.assertEqual(catalog["format"], "nipkaart-offstreet-catalog-3")
        self.assertEqual(catalog["source_count"], 4)
        self.assertTrue(catalog["complete"])
        source = catalog["source"]
        self.assertEqual(source["area"]["municipality"]["code"], "05913000")
        self.assertEqual(source["licence"], "DL-DE-ZERO-2.0")
        self.assertTrue(source["source_url"].endswith("/pr-dortmund.json"))
        rows = {r["external_id"]: r for r in catalog["records"]}
        self.assertEqual(
            rows["park-and-ride-dortmund-553258"]["geometry"]["coordinates"],
            [7.465905, 51.49663],
        )
        self.assertNotIn("parking-dortmund-101095", rows)
        for row in rows.values():
            self.assertEqual(row["facility_type"], "park_and_ride")
            self.assertEqual(
                set(row),
                {"external_id", "geometry", "name", "source_name", "facility_type"},
            )
        self.assertFalse(DATASET.supports_observations)

    def test_other_is_not_a_generic_garage(self) -> None:
        """Keep the original carPark check on all ordinary NRW selections."""
        standard = replace(SELECTION, source_type="carPark")
        with self.assertRaisesRegex(SourceError, "changed type"):
            standard.select(self.snapshot)
        with self.assertRaisesRegex(SourceError, "expected source"):
            SELECTION.select(
                replace(self.snapshot, resource_url=ParkingFeed.PR_NRW.value)
            )

    def test_regional_publication_needs_a_clock(self) -> None:
        """P+R bundles require the same publication evidence as regional parking."""
        bundle = replace(SELECTION, feed=ParkingFeed.PR_NRW)
        with self.assertRaisesRegex(SourceError, "missing bundle publication time"):
            bundle.select(
                replace(
                    self.snapshot, resource_url=bundle.feed.value, publication_time=None
                )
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
                fetch.assert_awaited_once_with(ParkingFeed.PR_DORTMUND)
                self.assertEqual(output.read_bytes(), previous)

    def test_new_pr(self) -> None:
        """Accept new P+R IDs while keeping VRR and garage copies separate."""
        site = self.snapshot.sites[0]
        new = replace(site, id="park-and-ride-dortmund-999999")
        copies = (
            replace(site, id="park-and-ride-vrr-12"),
            replace(site, id="parking-dortmund-123"),
        )
        publication = replace(self.snapshot, sites=(*self.snapshot.sites, new, *copies))
        self.assertEqual(len(SELECTION.select(publication)), 5)
        self.assertIn(new, SELECTION.select(publication))
