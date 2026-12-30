"""Protect the catalog-only Köln selection."""

import asyncio
import json
import unittest
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from app.cities.germany.koeln import GARAGES, Municipality
from app.datasets import DATASETS
from app.records import SourceError
from examples.koeln import DATASET, export_catalog
from examples.nrw import read_snapshot

FILES = sorted((Path(__file__).parent / "fixtures/nrw/koeln").glob("*.json"))


class KoelnTests(unittest.TestCase):
    """Check municipal responses without scheduling or uploading them."""

    def setUp(self) -> None:
        """Replay a complete response including disputed and event sites."""
        fetched = datetime.fromisoformat(FILES[0].stem).replace(tzinfo=UTC)
        self.snapshot = read_snapshot(FILES[0], GARAGES.feed, fetched)

    def test_catalog(self) -> None:
        """Only fixed identities survive changes in occupancy."""
        self.assertNotIn(DATASET.code, {d.code for d in DATASETS.values()})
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
                    [r["external_id"] for r in rows], sorted(GARAGES.expected)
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
                if file == FILES[0]:
                    first = rows
                else:
                    self.assertEqual(rows, first)
            self.assertEqual(list(Path(tmp).iterdir()), [output])

    def test_holds(self) -> None:
        """Keep Hauptbahnhof despite missing capacity and block all readings."""
        sites = GARAGES.select(self.snapshot)
        self.assertIn("PH01", {s.id for s in sites})
        self.assertEqual(
            GARAGES.excluded,
            {"PH03", "PH11", "D_P003"}
            | {s.id for s in self.snapshot.sites if s.id.startswith("W_")},
        )
        with self.assertRaisesRegex(SourceError, "maintenance"):
            asyncio.run(Municipality(self.snapshot).observe())

    def test_invalid_fetch(self) -> None:
        """A missing exclusion or changed identity cannot replace a valid file."""
        sites = self.snapshot.sites
        selected = next(s for s in sites if s.id == "PH01")
        with TemporaryDirectory() as tmp:
            output = Path(tmp) / "catalog.json"
            asyncio.run(export_catalog(output, FILES[0]))
            previous = output.read_bytes()
            for bad in (
                tuple(s for s in sites if s.id != "PH03"),
                tuple(s for s in sites if s != selected),
                tuple(replace(s, name="Other") if s == selected else s for s in sites),
                (*sites, replace(selected, id="new")),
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
