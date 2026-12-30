"""Protect the catalog-only Köln selection."""

import asyncio
import json
import unittest
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from app.adapters.germany.koeln import SELECTION
from app.datasets import DATASETS
from app.providers.mobidrom import read_snapshot
from app.records import SourceError
from examples.koeln import DATASET, export_catalog
from tests.samples import FOLLOW_UPS, PUBLICATIONS

FILE = PUBLICATIONS[SELECTION.feed]
FILES = (FILE, FOLLOW_UPS[SELECTION.feed])


class KoelnTests(unittest.TestCase):
    """Check municipal responses without scheduling or uploading them."""

    def setUp(self) -> None:
        """Replay a complete response including disputed and event sites."""
        fetched = datetime.fromisoformat(FILE.stem).replace(tzinfo=UTC)
        self.snapshot = read_snapshot(FILE, SELECTION.feed, fetched)

    def test_catalog(self) -> None:
        """Occupancy changes leave catalog identities unchanged."""
        self.assertIs(DATASET, DATASETS["de-koeln-garages"])
        with TemporaryDirectory() as tmp:
            output = Path(tmp) / "catalog.json"
            for file in FILES:
                self.assertEqual(asyncio.run(export_catalog(output, file)), 31)
                catalog = json.loads(output.read_bytes())
                self.assertEqual(catalog["format"], "nipkaart-offstreet-catalog-3")
                self.assertEqual(
                    catalog["source"]["area"]["municipality"]["code"], "05315000"
                )
                self.assertEqual(catalog["source"]["licence"], "DL-DE-ZERO-2.0")
                self.assertTrue(catalog["complete"])
                rows = catalog["records"]
                self.assertEqual(
                    [r["external_id"] for r in rows],
                    sorted(r["external_id"] for r in rows),
                )
                for row in rows:
                    self.assertEqual(row["facility_type"], "garage")
                    self.assertEqual(
                        set(row),
                        {
                            "external_id",
                            "name",
                            "source_name",
                            "geometry",
                            "facility_type",
                        },
                    )
                if file == FILE:
                    first = rows
                else:
                    self.assertEqual(rows, first)
            self.assertEqual(list(Path(tmp).iterdir()), [output])

    def test_holds(self) -> None:
        """Keep Hauptbahnhof despite missing capacity and block all readings."""
        sites = SELECTION.select(self.snapshot)
        self.assertIn("PH01", {s.id for s in sites})
        self.assertTrue({"PH03", "PH11", "D_P003"}.isdisjoint(s.id for s in sites))
        self.assertFalse(any(s.id.startswith("W_") for s in sites))
        self.assertFalse(DATASET.supports_observations)

    def test_current_selection(self) -> None:
        """Forward additions, renames and absences without guessing arena access."""
        first = next(s for s in self.snapshot.sites if s.id == "PH01")
        changed = replace(first, name="New name")
        new = replace(first, id="PH99")
        unknown = replace(first, id="D_P999")
        result = SELECTION.select(replace(self.snapshot, sites=(new, unknown, changed)))
        self.assertEqual(result, (changed, new))

    def test_invalid_fetch(self) -> None:
        """An invalid selection cannot replace a valid file."""
        sites = self.snapshot.sites
        selected = next(s for s in sites if s.id == "PH01")
        with TemporaryDirectory() as tmp:
            output = Path(tmp) / "catalog.json"
            asyncio.run(export_catalog(output, FILE))
            previous = output.read_bytes()
            for bad in (
                (),
                (*sites, selected),
                (replace(selected, longitude=50),),
                (replace(selected, type="other"),),
            ):
                with (
                    patch(
                        "mobidrom.MOBIDROM.parking_collection",
                        return_value=replace(self.snapshot, sites=bad),
                    ),
                    self.assertRaises(SourceError),
                ):
                    asyncio.run(export_catalog(output))
                self.assertEqual(output.read_bytes(), previous)
