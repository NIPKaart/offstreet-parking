"""Replay both operator feeds and keep the Köln pilot catalog-only."""

import asyncio
import json
import unittest
from dataclasses import replace
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from mobidrom import ParkingFeed

from app.cities.germany.contipark_koeln import GARAGES
from app.datasets import DATASETS
from app.observations import collect_observations
from app.records import SourceError
from examples.contipark_koeln import DATASET, export_catalog
from examples.nrw import read_snapshot

ROOT = Path(__file__).parent / "fixtures/nrw"
FILE = ROOT / "contipark/20261230T004125Z.json"


class OperatorTests(unittest.TestCase):
    """Check municipal overlap exclusions, access and source evidence."""

    def setUp(self) -> None:
        """Read the complete operator publication."""
        self.fetched = datetime.fromisoformat(FILE.stem)
        self.snapshot = read_snapshot(FILE, GARAGES.feed, self.fetched)

    def test_evidence(self) -> None:
        """Preserve both raw assignment sets independently of occupancy."""
        apcoa = read_snapshot(
            ROOT / "apcoa" / FILE.name, ParkingFeed.PARKING_APCOA, self.fetched
        )
        for snapshot, total, assigned in ((self.snapshot, 143, 76), (apcoa, 81, 65)):
            self.assertEqual(len(snapshot.sites), total)
            self.assertFalse(snapshot.duplicate_ids)
            self.assertTrue(all(s.available_spaces is None for s in snapshot.sites))
            self.assertEqual(
                sum(
                    any(a.user == "disabled" for a in s.assigned_for or ())
                    for s in snapshot.sites
                ),
                assigned,
            )
        with self.assertRaises(SourceError):
            GARAGES.select(apcoa)

    def test_catalog(self) -> None:
        """Keep only six public garages and the required attribution."""
        with TemporaryDirectory() as tmp:
            output = Path(tmp) / "catalog.json"
            self.assertEqual(asyncio.run(export_catalog(output, FILE)), 6)
            data = json.loads(output.read_bytes())
            self.assertEqual(list(output.parent.iterdir()), [output])
        self.assertEqual(data["format"], "nipkaart-offstreet-catalog-3")
        self.assertTrue(data["complete"])
        self.assertEqual(data["source"]["licence"], "DL-DE-BY-2.0")
        self.assertIn(data["source"]["publisher"], data["source"]["attribution"])
        self.assertEqual(data["source"]["area"]["municipality"]["code"], "05315000")
        self.assertEqual(
            {r["name"] for r in data["records"]},
            {
                "Mülheim",
                "Neptunplatz",
                "Kalk",
                "Am Zoo",
                "Galerie Wiener Platz",
                "Am Willy-Millowitsch-Platz",
            },
        )
        for row in data["records"]:
            self.assertEqual(
                set(row),
                {"external_id", "geometry", "name", "source_name", "facility_type"},
            )
            self.assertEqual(row["facility_type"], "garage")
            self.assertIn(row["external_id"], GARAGES.expected)

    def test_no_observations(self) -> None:
        """Reject manual observation requests even if the pilot is registered."""
        self.assertNotIn(DATASET.code, {d.code for d in DATASETS.values()})
        with (
            patch.dict(DATASETS, {"pilot": DATASET}),
            self.assertRaisesRegex(SourceError, "does not support observations"),
        ):
            asyncio.run(collect_observations("pilot"))

    def test_access(self) -> None:
        """New restrictions, uncertain closure or a relocated point require review."""
        first = GARAGES.select(self.snapshot)[0]
        for changed in (
            replace(first, temporary_closed=True),
            replace(first, temporary_closed=None),
            replace(first, specific_access_information=("Private",)),
            replace(first, opening_times_description=None),
            replace(first, longitude=first.longitude + 0.001),
        ):
            sites = tuple(changed if s == first else s for s in self.snapshot.sites)
            with self.assertRaises(SourceError):
                GARAGES.select(replace(self.snapshot, sites=sites))

    def test_roster(self) -> None:
        """Reject loss of any local ID even at an unchanged response size."""
        sites = self.snapshot.sites
        self.assertEqual(len(GARAGES.excluded), 18)
        for identity in (*GARAGES.expected, *GARAGES.excluded):
            changed = tuple(
                replace(s, id="replacement") if s.id == identity else s for s in sites
            )
            with self.assertRaises(SourceError):
                GARAGES.select(replace(self.snapshot, sites=changed))
        with self.assertRaisesRegex(SourceError, "roster"):
            GARAGES.select(
                replace(
                    self.snapshot,
                    sites=tuple(s for s in sites if s.id not in GARAGES.excluded),
                )
            )
