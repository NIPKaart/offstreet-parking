"""Offline checks for the NRW trial with synthetic source rows."""

import json
import unittest
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory

from examples import nrw

FIXTURES = Path(__file__).parent / "fixtures" / "nrw"


def site(identity: str, **values: object) -> dict:
    """Build a single Parking Light site."""
    return {
        "id": identity,
        "type": "carPark",
        "name": "PH 01 - Example",
        "locationAndDimension": {
            "coordinatesForDisplay": {"latitude": 51.2, "longitude": 6.8}
        },
        **values,
    }


class NRWTests(unittest.TestCase):
    """Exercise candidate selection and general observations together."""

    def test_original_ids_and_matching_selection(self) -> None:
        """Preserve full IDs and select P+R by description as well as by name."""
        sites = [
            site(
                "1[Example S ]", name="Example S ", description="Park and Ride Example"
            ),
            site("1[Area]", type="offStreetParkingGround", availableSpaces=80),
            site("10[Garage]", availableSpaces=0, numberOfSpaces=20),
            site("26[PH 26 - Luisenstraße]"),
            site("47[PH 47 - Rheinterrasse]"),
            site("2[Other]", name="Other"),
        ]
        catalog, observations = nrw.trial("duesseldorf", sites)
        for records in (catalog, observations):
            self.assertEqual(
                [row["external_id"] for row in records], ["10[Garage]", "1[Example S ]"]
            )
        self.assertEqual(catalog[0]["facility_type"], "garage")
        self.assertEqual(
            catalog[1],
            {
                "external_id": "1[Example S ]",
                "name": "Example S",
                "source_name": "Example S ",
                "facility_type": "park_and_ride",
                "geometry": {"type": "Point", "coordinates": [6.8, 51.2]},
            },
        )
        self.assertEqual(observations[0]["available"], 0)
        self.assertEqual(observations[0]["status"], "counting")
        self.assertIsNone(observations[1]["observed_at"])
        self.assertIsNone(observations[1]["capacity"])
        self.assertIsNone(observations[1]["available"])

    def test_koeln_holds_conflicts_and_event_parking(self) -> None:
        """Generic carPark alone does not establish a publicly usable garage."""
        sites = [site(key) for key in ("W_P001", "PH03", "D_P003", "D_P002", "PH02")]
        catalog, observations = nrw.trial("koeln", sites)
        for records in (catalog, observations):
            self.assertEqual(
                [row["external_id"] for row in records], ["D_P002", "PH02"]
            )

    def test_age_at_retrieval_and_change_by_id(self) -> None:
        """Compare known pairs including zero. Exactly 10 minutes is in range."""
        now = datetime(2026, 1, 2, 12, tzinfo=UTC)
        rows = [
            nrw.observation(
                site(key, numberOfSpaces=10, availableSpaces=free, lastUpdate=updated)
            )
            for key, free, updated in (
                ("a", 0, "2026-01-02T11:50:00Z"),
                ("b", 2, "2026-01-02T11:49:58Z"),
                ("c", 3, None),
                ("d", None, "2026-01-02T10:00:00Z"),
            )
        ]
        metrics, counts = nrw.compare(rows, now, {"b": 2, "a": 1, "d": 0})
        self.assertEqual(counts, {"a": 0, "b": 2, "c": 3})
        self.assertEqual(metrics["median_age_s"], 601)
        self.assertEqual(metrics["older_than_10m"], 1)
        self.assertEqual(metrics["dated_free"], 2)
        self.assertEqual(metrics["comparable"], 2)
        self.assertEqual(metrics["changed"], 1)
        with self.assertRaises(ValueError):
            nrw.compare([{**rows[3], "observed_at": "2026-01-02T12:05:01Z"}], now, {})

    def test_preserve_source_time_and_closed_counts(self) -> None:
        """A positive count cannot override closure or make an old value current."""
        row = site(
            "PH02",
            lastUpdate="2026-01-01T01:00:00+01:00",
            isOpenNow=False,
            availableSpaces=6,
            numberOfSpaces=12,
        )
        self.assertEqual(
            nrw.observation(row),
            {
                "external_id": "PH02",
                "observed_at": "2026-01-01T00:00:00Z",
                "source_state": "ok",
                "status": "closed",
                "capacity": 12,
                "available": 6,
            },
        )
        unknown = nrw.observation(site("PH01", availableSpaces=0, isOpenNow=True))
        self.assertIsNone(unknown["available"])
        self.assertEqual(unknown["status"], "open")

    def test_invalid_input_never_yields_a_partial_pair(self) -> None:
        """Check identities before filtering, plus the selected dates and counts."""
        for bad in (
            site(" "),
            site("PH01 "),
            site("PH01", type="offStreetParkingGround"),
            site("PH02", lastUpdate="2026-01-01T02:00:00"),
            site("PH02", availableSpaces=-1),
            site("PH02", numberOfSpaces=True),
            site("PH02", isOpenNow="false"),
        ):
            with self.subTest(row=bad), self.assertRaises((ValueError, TypeError)):
                nrw.trial("koeln", [site("PH01"), bad])
        with self.assertRaises(ValueError):
            nrw.trial("koeln", [site("W_P001")])

    def test_saved_snapshots(self) -> None:
        """Replay both actual feeds including hidden sites and missing capacities."""
        for city, garages, rides, missing, dated, stale, age in (
            ("duesseldorf", 41, 22, 60, 58, 0, 312.313),
            ("koeln", 32, 0, 2, 62, 29, 598.9095),
        ):
            with self.subTest(city=city):
                paths = sorted((FIXTURES / city).glob("*.json"), reverse=True)
                summary = nrw.summarize(nrw.replay(city, paths))
                self.assertEqual(summary["polls"], 2)
                self.assertEqual(
                    summary["distinct"], {"garage": garages, "park_and_ride": rides}
                )
                self.assertEqual(summary["present_every_poll"], garages + rides)
                self.assertEqual(summary["without_capacity"], missing)
                self.assertEqual(summary["dated_free"], dated)
                self.assertEqual(summary["older_than_10m"], stale)
                self.assertEqual(summary["median_age_s"], age)
                with self.assertRaisesRegex(ValueError, "Duplicate retrieval"):
                    list(nrw.replay(city, paths * 2))

    def test_summary_compares_adjacent_source_times_and_pools_ages(self) -> None:
        """A missing count still has a clock. A missing site breaks both pairs."""

        def reading(key: str, minute: int, free: int | None) -> dict:
            return site(
                key,
                numberOfSpaces=10,
                availableSpaces=free,
                lastUpdate=f"2026-01-02T11:{minute}:00Z",
            )

        rows = [
            [reading("PH01", 59, 0), reading("PH02", 58, 1)],
            [reading("PH01", 57, None)],
            [reading("PH01", 59, 2), reading("PH02", 58, None)],
        ]
        with TemporaryDirectory() as directory:
            files = []
            for index, sites in enumerate(rows):
                path = Path(directory) / f"20260102T120{index}00Z.json"
                path.write_text(
                    json.dumps({"parkingPublicationLight": {"parkingSite": sites}}),
                    encoding="utf-8",
                )
                files.append(path)
            summary = nrw.summarize(nrw.replay("koeln", files[::-1]))
        self.assertEqual(summary["source_rows"], [1, 2])
        self.assertEqual(summary["source_free"], [0, 2])
        self.assertEqual(summary["present_every_poll"], 1)
        self.assertEqual(summary["time_pairs"], 2)
        self.assertEqual(summary["clock_regressions"], 1)
        self.assertEqual(summary["comparable"], 0)
        self.assertEqual(summary["median_age_s"], 120)
