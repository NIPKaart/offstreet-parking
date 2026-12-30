"""Offline checks for the NRW trial with saved and synthetic responses."""

import json
import unittest
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import AsyncMock, MagicMock

from mobidrom import (
    MOBIDROM,
    MOBIDROMConnectionError,
    MOBIDROMDataError,
    ParkingFeed,
    ParkingPublication,
    ParkingSite,
)

from app.records import SourceError
from examples import nrw
from tests.samples import FOLLOW_UPS, PUBLICATIONS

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


def publication(rows: list[dict]) -> ParkingPublication:
    """Pass synthetic rows through the release parser too."""
    return ParkingPublication.from_dict(
        {"parkingPublicationLight": {"parkingSite": rows}},
        resource_url="fixture",
        fetched_at=datetime(2026, 1, 2, tzinfo=UTC),
    )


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
        catalog, observations = nrw.trial("duesseldorf", publication(sites))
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
        catalog, observations = nrw.trial("koeln", publication(sites))
        for records in (catalog, observations):
            self.assertEqual(
                [row["external_id"] for row in records], ["D_P002", "PH02"]
            )

    def test_age_at_retrieval_and_change_by_id(self) -> None:
        """Compare known pairs including zero. Exactly 10 minutes is in range."""
        now = datetime(2026, 1, 2, 12, tzinfo=UTC)
        rows = [
            nrw.observation(
                ParkingSite.from_dict(
                    site(
                        key, numberOfSpaces=10, availableSpaces=free, lastUpdate=updated
                    )
                )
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
            nrw.observation(ParkingSite.from_dict(row)),
            {
                "external_id": "PH02",
                "observed_at": "2026-01-01T00:00:00Z",
                "source_state": "ok",
                "status": "closed",
                "capacity": 12,
                "available": 6,
            },
        )
        unknown = nrw.observation(
            ParkingSite.from_dict(site("PH01", availableSpaces=0, isOpenNow=True))
        )
        self.assertIsNone(unknown["available"])
        self.assertEqual(unknown["status"], "open")

    def test_invalid_input_never_yields_a_partial_pair(self) -> None:
        """Check identities before filtering, plus the selected dates and counts."""
        for bad in (
            site(" "),
            site("PH01 "),
            site("PH01", type="offStreetParkingGround"),
            site("PH02", lastUpdate="2026-01-01T02:00:00"),
            site("PH02", numberOfSpaces=True),
            site("PH02", isOpenNow="false"),
        ):
            with (
                self.subTest(row=bad),
                self.assertRaises((ValueError, MOBIDROMDataError, SourceError)),
            ):
                nrw.trial("koeln", publication([site("PH01"), bad]))
        with self.assertRaises(ValueError):
            nrw.trial("koeln", publication([site("W_P001")]))

    def test_saved_snapshots(self) -> None:
        """Replay both actual feeds including hidden sites and missing capacities."""
        for city, garages, rides, missing, dated, stale, age in (
            ("duesseldorf", 41, 22, 60, 58, 0, 312.313),
            ("koeln", 32, 0, 2, 62, 29, 598.9095),
        ):
            with self.subTest(city=city):
                feed = nrw.FEEDS[city]
                paths = [FOLLOW_UPS[feed], PUBLICATIONS[feed]]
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

    def test_bottrop_conflicts_before_selection(self) -> None:
        """All rows remain inspectable even when mapping by ID would lose sites."""
        path = FIXTURES / "bottrop" / "20261229T144844Z.json"
        result = nrw.read_snapshot(
            path,
            ParkingFeed.PARKING_BOTTROP,
            datetime(2026, 12, 29, 14, 48, 44, tzinfo=UTC),
        )
        self.assertEqual(result.received_count, 33)
        self.assertEqual(len({s.id for s in result.sites}), 18)
        self.assertEqual(len(result.duplicate_ids), 14)
        key = "parking-citycenter-bottrop-11"
        self.assertCountEqual(
            [s.number_of_spaces for s in result.sites if s.id == key], [45, 71, 71]
        )
        with self.assertRaisesRegex(SourceError, key):
            nrw.validate_ids(result)

    def test_empty_response_has_context(self) -> None:
        """A missing or empty list cannot yield a snapshot or a regional fallback."""
        with TemporaryDirectory() as directory:
            path = Path(directory) / "20261229T130207Z.json"
            for payload in ({}, {"parkingSite": []}):
                path.write_text(
                    json.dumps(
                        {"modelBaseVersion": "3", "parkingPublicationLight": payload}
                    ),
                    encoding="utf-8",
                )
                with self.assertRaises(SourceError) as error:
                    nrw.read_snapshot(
                        path,
                        ParkingFeed.PR_BONN,
                        datetime(2026, 12, 29, 13, 2, 7, tzinfo=UTC),
                    )
                self.assertIsInstance(error.exception.__cause__, MOBIDROMDataError)
                self.assertIn("pr-bonn.json", str(error.exception))
                self.assertIn("2026-12-29T13:02:07Z", str(error.exception))

    def test_replacement_at_equal_count_is_not_completeness_evidence(self) -> None:
        """Report a local sample even when the expected set cannot be established."""
        published = "2026-01-02T11:59:30.123456789Z"
        with TemporaryDirectory() as directory:
            paths = []
            for index, key in enumerate(("PH02", "PH04")):
                path = Path(directory) / f"20260102T120{index}00Z.json"
                rows = [
                    site("PH01", numberOfSpaces=10, availableSpaces=0),
                    site(key, numberOfSpaces=10, availableSpaces=-1),
                ]
                path.write_text(
                    json.dumps(
                        {
                            "parkingPublicationLight": {
                                "publicationTime": published,
                                "parkingSite": rows,
                            }
                        }
                    ),
                    encoding="utf-8",
                )
                paths.append(path)
            results = list(nrw.replay("koeln", paths))
        for result in results:
            self.assertIsNone(result["complete"])
            self.assertEqual(result["publication_time"], published)
            self.assertEqual(result["source_free"], 1)
            self.assertEqual(
                [x["available"] for x in result["observations"]], [0, None]
            )
            self.assertIsNone(result["observations"][0]["observed_at"])
        summary = nrw.summarize(iter(results))
        self.assertEqual(summary["source_rows"], [2, 2])
        self.assertEqual(summary["present_every_poll"], 1)


class ClientTests(unittest.IsolatedAsyncioTestCase):
    """Exercise the installed client with offline HTTP responses."""

    async def test_no_fallback(self) -> None:
        """Neither an empty HTTP 200 nor a partial HTTP response yields records."""
        session = MagicMock()
        response = session.get.return_value.__aenter__.return_value
        response.raise_for_status = MagicMock()
        response.read = AsyncMock(
            return_value=b'{"modelBaseVersion":"3","parkingPublicationLight":{}}'
        )
        async with MOBIDROM(session=session) as client:
            response.status = 200
            with self.assertRaises(MOBIDROMDataError):
                await client.parking_collection(ParkingFeed.PR_BONN)
            response.status = 206
            with self.assertRaises(MOBIDROMConnectionError):
                await client.parking_collection(ParkingFeed.PR_BONN)
        self.assertEqual(
            [str(call.args[0]) for call in session.get.call_args_list],
            [ParkingFeed.PR_BONN.value] * 2,
        )
