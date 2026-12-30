"""Exercise the local Düsseldorf pair with saved municipal responses."""

import asyncio
import json
import unittest
from dataclasses import replace
from datetime import datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from app.adapters.germany.duesseldorf import SELECTION, Municipality
from app.datasets import DATASETS
from app.providers.mobidrom import read_snapshot
from app.records import SourceError, timestamp
from examples.duesseldorf import DATASET, export_pair
from tests.samples import FOLLOW_UPS, PUBLICATIONS

FILE = PUBLICATIONS[SELECTION.feed]
FILES = (FILE, FOLLOW_UPS[SELECTION.feed])
KAISER = "34[PH 34 - Kaiser-Park]"


class DuesseldorfTests(unittest.TestCase):
    """The local pilot must never schedule uploads."""

    def setUp(self) -> None:
        """Read a real snapshot for each independent test."""
        self.snapshot = read_snapshot(
            FILE, SELECTION.feed, datetime.fromisoformat(FILE.stem)
        )

    def test_local_pair(self) -> None:
        """Both fixtures must produce matching identities and complete selections."""
        self.assertIs(DATASET, DATASETS["de-duesseldorf-garages"])
        self.assertFalse(DATASET.catalog_enabled)
        self.assertEqual(len(FILES), 2)
        with TemporaryDirectory() as tmp:
            directory = Path(tmp)
            for path in FILES:
                self.assertEqual(asyncio.run(export_pair(directory, path)), 31)
                catalog = json.loads((directory / "catalog.json").read_bytes())
                observations = json.loads(
                    (directory / "observations.json").read_bytes()
                )
                self.assertEqual(catalog["format"], "nipkaart-offstreet-catalog-3")
                self.assertEqual(
                    observations["format"], "nipkaart-offstreet-observations-3"
                )
                self.assertEqual(catalog["records"], observations["identity_records"])
                self.assertEqual(catalog["retrieved_at"], observations["fetched_at"])
                self.assertEqual(
                    catalog["retrieved_at"],
                    timestamp(datetime.fromisoformat(path.stem)),
                )
                area = catalog["source"]["area"]
                self.assertEqual(area["subdivision"], "DE-NW")
                self.assertEqual(
                    area["municipality"],
                    {"scheme": "de-ags", "code": "05111000", "name": "Düsseldorf"},
                )
                self.assertEqual(catalog["source"]["licence"], "DL-DE-BY-2.0")
                for payload in (catalog, observations):
                    self.assertEqual(
                        [r["external_id"] for r in payload["records"]],
                        sorted(r["external_id"] for r in catalog["records"]),
                    )
                for row in catalog["records"]:
                    self.assertEqual(row["facility_type"], "garage")
                    self.assertNotIn("capacity", row)
                    self.assertTrue(
                        row["source_name"].startswith("PH ")
                        or row["external_id"] == "103[Heerdt]"
                    )
                    self.assertNotIn(
                        row["external_id"],
                        {"26[PH 26 - Luisenstraße]", "47[PH 47 - Rheinterrasse]"},
                    )

    def test_live_pair_fetches_once(self) -> None:
        """Both files must share even a changing upstream response."""
        with (
            TemporaryDirectory() as tmp,
            patch(
                "mobidrom.MOBIDROM.parking_collection", return_value=self.snapshot
            ) as fetch,
        ):
            asyncio.run(export_pair(Path(tmp)))
            fetch.assert_awaited_once_with(SELECTION.feed)

    def test_changing_capacity_and_clocks(self) -> None:
        """Keep zero, unknown, closure and regressing source time distinct."""
        site = next(r for r in self.snapshot.sites if r.id == KAISER)
        source = Municipality(self.snapshot)
        catalog = asyncio.run(source.collect())
        self.assertEqual(site.number_of_spaces, 75)
        older = site.last_update - timedelta(hours=1)
        for total, free, opened, clock, status, available in (
            (335, 0, True, older, "counting", 0),
            (335, 52, False, None, "closed", 52),
            (None, 52, True, None, "open", None),
            (0, 0, None, None, None, None),
        ):
            changed = replace(
                site,
                number_of_spaces=total,
                available_spaces=free,
                is_open_now=opened,
                last_update=clock,
            )
            snapshot = replace(
                self.snapshot,
                sites=tuple(
                    changed if r.id == KAISER else r for r in self.snapshot.sites
                ),
            )
            result = asyncio.run(Municipality(snapshot).observe())
            self.assertEqual(catalog.records, result.identity_records)
            row = next(r for r in result.records if r["external_id"] == KAISER)
            self.assertEqual(row["capacity"], total or None)
            self.assertEqual(row["available"], available)
            self.assertEqual(row["status"], status)
            self.assertEqual(row["observed_at"], timestamp(clock))

    def test_drift_preserves_both_files(self) -> None:
        """Reject invalid geometry before replacing either output."""
        with TemporaryDirectory() as tmp:
            directory = Path(tmp)
            asyncio.run(export_pair(directory, FILE))
            previous = {p: p.read_bytes() for p in directory.iterdir()}
            path = directory / FILE.name
            body = json.loads(FILE.read_bytes())
            rows = body["parkingPublicationLight"]["parkingSite"]
            site = next(r for r in rows if r["id"] == KAISER)
            rows.remove(site)
            point = site["locationAndDimension"]["coordinatesForDisplay"]
            for replacement in (
                *(
                    {
                        **site,
                        "locationAndDimension": {
                            "coordinatesForDisplay": {**point, **outside}
                        },
                    }
                    for outside in (
                        {"longitude": 6.71},
                        {"longitude": 6.81},
                        {"latitude": 51.20},
                        {"latitude": 51.25},
                    )
                ),
            ):
                body["parkingPublicationLight"]["parkingSite"] = (
                    [*rows, replacement] if replacement else rows
                )
                path.write_text(json.dumps(body))
                with self.assertRaisesRegex(SourceError, "34.*Kaiser-Park"):
                    asyncio.run(export_pair(directory, path))
                self.assertEqual(previous, {p: p.read_bytes() for p in previous})

    def test_selection_changes(self) -> None:
        """Use PH numbers for holds, preserving the full upstream identity."""
        first = next(site for site in self.snapshot.sites if site.id == KAISER)
        new = replace(first, id="999[PH 99 - New]", name="New")
        held = replace(first, id="999[PH 07 - Renamed]")
        copies = (
            held,
            replace(first, id="999[P+R New]"),
            replace(first, id="999[PQu 03 - New]"),
        )
        source = Municipality(replace(self.snapshot, sites=(new, *copies)))
        for result in (asyncio.run(source.collect()), asyncio.run(source.observe())):
            self.assertEqual(result.total_count, 1)
            self.assertEqual(result.records[0]["external_id"], new.id)
