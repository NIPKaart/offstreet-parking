"""Protect the reviewed garage selection and its general counts."""

import asyncio
import json
import unittest
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory

from app.adapters.germany.wuppertal import SELECTION, Municipality
from app.datasets import DATASETS
from app.providers.mobidrom import read_snapshot
from app.records import SourceError
from examples.wuppertal import DATASET, export_pair
from tests.samples import FOLLOW_UPS, PUBLICATIONS

FILE = PUBLICATIONS[SELECTION.feed]


class WuppertalTests(unittest.TestCase):
    """Replay the full municipal feed without contacting R2."""

    def setUp(self) -> None:
        """Read the recorded publication using the package parser."""
        fetched = datetime.fromisoformat(FILE.stem).replace(tzinfo=UTC)
        self.snapshot = read_snapshot(FILE, SELECTION.feed, fetched)

    def test_pair(self) -> None:
        """Keep closed garages closed even with a positive general count."""
        self.assertIs(DATASET, DATASETS["de-wuppertal-garages"])
        self.assertFalse(DATASET.catalog_enabled)
        with TemporaryDirectory() as tmp:
            directory = Path(tmp)
            self.assertEqual(asyncio.run(export_pair(directory, FILE)), 5)
            catalog = json.loads((directory / "catalog.json").read_bytes())
            live = json.loads((directory / "observations.json").read_bytes())
        self.assertEqual(catalog["format"], "nipkaart-offstreet-catalog-3")
        self.assertEqual(live["format"], "nipkaart-offstreet-observations-3")
        self.assertEqual(catalog["records"], live["identity_records"])
        self.assertEqual(catalog["source"]["area"]["municipality"]["code"], "05124000")
        self.assertEqual(catalog["source"]["licence"], "DL-DE-ZERO-2.0")
        rows = {r["external_id"]: r for r in live["records"]}
        city = rows["18[City Arkaden]"]
        self.assertEqual(city["status"], "closed")
        self.assertEqual(city["available"], 650)
        self.assertEqual(city["observed_at"], "2026-12-29T23:39:50.773000Z")
        self.assertNotIn("assignedFor", json.dumps([catalog, live]))

    def test_repeat(self) -> None:
        """A new general reading must leave the catalog and closure intact."""
        path = FOLLOW_UPS[SELECTION.feed]
        fetched = datetime.fromisoformat(path.stem).replace(tzinfo=UTC)
        latest = read_snapshot(path, SELECTION.feed, fetched)
        first = asyncio.run(Municipality(self.snapshot).observe())
        second = asyncio.run(Municipality(latest).observe())
        self.assertEqual(first.identity_records, second.identity_records)
        for batch, count in ((first, 233), (second, 234)):
            row = next(
                r for r in batch.records if r["external_id"] == "35[Hofaue City]"
            )
            self.assertEqual(row["available"], count)
            self.assertEqual(row["status"], "closed")

    def test_assignment_independence(self) -> None:
        """No subgroup may supply a count, capacity or catalog attribute."""
        source = Municipality(self.snapshot)
        sites = tuple(replace(s, assigned_for=None) for s in self.snapshot.sites)
        stripped = Municipality(replace(self.snapshot, sites=sites))
        self.assertEqual(asyncio.run(source.collect()), asyncio.run(stripped.collect()))
        self.assertEqual(asyncio.run(source.observe()), asyncio.run(stripped.observe()))
        sites = tuple(
            replace(s, available_spaces=None, last_update=None, is_open_now=True)
            for s in self.snapshot.sites
        )
        missing = Municipality(replace(self.snapshot, sites=sites))
        for row in asyncio.run(missing.observe()).records:
            self.assertIsNone(row["available"])
            self.assertIsNone(row["observed_at"])
            self.assertEqual(row["status"], "open")

    def test_changed_selection(self) -> None:
        """Ignore unclassified additions and allow missing IDs through both streams."""
        first = SELECTION.select(self.snapshot)[0]
        extra = replace(first, id="62[New]")
        source = Municipality(replace(self.snapshot, sites=(first, extra)))
        for result in (asyncio.run(source.collect()), asyncio.run(source.observe())):
            self.assertEqual(result.total_count, 1)
            self.assertEqual(result.records[0]["external_id"], first.id)
        for sites in ((extra,), (first, extra, extra)):
            source = Municipality(replace(self.snapshot, sites=sites))
            for method in (source.collect, source.observe):
                with self.assertRaises(SourceError):
                    asyncio.run(method())
