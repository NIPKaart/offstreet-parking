"""Bounded NRW review example using the real v3 writers, without registration."""

import json
import unittest
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import AsyncMock, MagicMock, patch

from mobidrom import MOBIDROM, ParkingFeed

from app.datasets import DATASETS
from app.export import export_dataset
from app.observations import export_observations
from app.providers.mobidrom import FacilitySelection, MobidromObservations
from app.records import SourceError

# See docs/sources.md for the independent city listing and review boundary.
DOM = FacilitySelection(
    feed=ParkingFeed.PARKING_KOELN,
    bounds=(6.959, 50.9395, 6.962, 50.941),
    source_type="carPark",
    facility_type="garage",
    includes={"PH02", "PH09"}.__contains__,
)
FIXTURES = Path(__file__).parent / "fixtures" / "nrw" / "koeln"


class Sample(MobidromObservations):
    """Use the shared provider for a bounded, test-only selection."""

    selection = DOM


class SelectionTests(unittest.IsolatedAsyncioTestCase):
    """Feed saved HTTP bodies through the pinned client and real export functions."""

    def setUp(self) -> None:
        """Use a temporary dataset and isolated delivery paths."""
        self.session = MagicMock()
        self.response = MagicMock(status=200)
        self.session.get.return_value.__aenter__.return_value = self.response
        self.client = MOBIDROM(session=self.session)
        self.enterContext(
            patch("app.providers.mobidrom.MOBIDROM", return_value=self.client)
        )
        template = DATASETS["de-hamburg-pr"]
        dataset = replace(
            template,
            code="test-koeln",
            selection="dom-review",
            description=replace(
                template.description,
                name="Köln test",
                publisher="Stadt Köln",
                source_url=DOM.feed.value,
                licence="DL-DE-ZERO-2.0",
                terms_url="https://www.govdata.de/dl-de/zero-2-0",
                attribution="Stadt Köln",
                subdivision="DE-NW",
                municipality_name="Köln",
                municipality_code="05315000",
                bounds=DOM.bounds,
            ),
            source=Sample,
        )
        self.enterContext(patch.dict(DATASETS, {"test": dataset}))
        # unittest owns cleanup through enterContext.
        self.directory = Path(self.enterContext(TemporaryDirectory()))  # pylint: disable=consider-using-with

    async def test_complete_sample(self) -> None:
        """Verify both real responses against the same independently scoped list."""
        for path in sorted(FIXTURES.glob("*.json")):
            self.response.read = AsyncMock(return_value=path.read_bytes())
            for export in (export_dataset, export_observations):
                output = self.directory / export.__name__
                self.assertEqual(await export("test", output), 2)
                payload = json.loads(output.read_bytes())
                self.assertEqual(payload["source_count"], 2)
                self.assertEqual(
                    [r["external_id"] for r in payload["records"]], ["PH02", "PH09"]
                )
                if export is export_observations:
                    self.assertEqual(
                        payload["format"], "nipkaart-offstreet-observations-3"
                    )
                    self.assertEqual(
                        [r["source_name"] for r in payload["identity_records"]],
                        ["Am Dom", "Philharmonie"],
                    )
                    self.assertEqual(payload["records"][0]["available"], 0)
        self.assertEqual(self.session.get.call_count, 4)

    async def test_reject_drift_without_replacing_either_file(self) -> None:
        """No failing selection may overwrite the last good bytes or switch feeds."""
        body = next(FIXTURES.glob("*.json")).read_bytes()
        first, second = [
            next(
                r
                for r in json.loads(body)["parkingPublicationLight"]["parkingSite"]
                if r["id"] == key
            )
            for key in ("PH02", "PH09")
        ]
        moved = {
            **first,
            "locationAndDimension": {
                "coordinatesForDisplay": {"latitude": 6.96, "longitude": 50.94}
            },
        }
        newcomer = {**second, "id": "PH99"}
        for export in (export_dataset, export_observations):
            output = self.directory / export.__name__
            self.response.read = AsyncMock(return_value=body)
            await export("test", output)
            original = output.read_bytes()
            for rows, reason in (
                (None, "parkingSite"),
                ([], "parkingSite"),
                ([newcomer], "empty facility selection"),
                ([first, second, newcomer, newcomer], "duplicate.*PH99"),
                ([first, second, first], "duplicate.*PH02"),
                ([{**first, "name": " "}, second], "missing name.*PH02"),
                ([{**first, "type": "other"}, second], "changed type.*PH02"),
                ([moved, second], "outside area.*PH02"),
            ):
                with self.subTest(export=export.__name__, reason=reason):
                    data = {} if rows is None else {"parkingSite": rows}
                    self.response.read = AsyncMock(
                        return_value=json.dumps(
                            {"modelBaseVersion": "3", "parkingPublicationLight": data}
                        ).encode()
                    )
                    self.session.get.reset_mock()
                    with self.assertRaisesRegex(
                        SourceError, rf"parkplaetze-koeln.json at .*Z: .*{reason}"
                    ):
                        await export("test", output)
                    self.session.get.assert_called_once()
                    self.assertEqual(
                        str(self.session.get.call_args.args[0]), DOM.feed.value
                    )
                    self.assertEqual(output.read_bytes(), original)

    async def test_distribution_is_bound_to_review(self) -> None:
        """A populated regional response cannot silently replace the city feed."""
        self.response.read = AsyncMock(
            return_value=next(FIXTURES.glob("*.json")).read_bytes()
        )
        publication = await self.client.parking_collection(DOM.feed)
        with (
            patch.object(type(publication), "complete", new=False),
            self.assertRaisesRegex(SourceError, "incomplete publication"),
        ):
            DOM.select(publication)
        bundle = replace(publication, resource_url=ParkingFeed.PARKING_NRW.value)
        with self.assertRaisesRegex(SourceError, "expected source"):
            DOM.select(bundle)
        with self.assertRaisesRegex(SourceError, "publication time"):
            replace(DOM, feed=ParkingFeed.PARKING_NRW).select(
                replace(bundle, publication_time=None)
            )
        with self.assertRaises(ValueError):
            replace(DOM, bounds=(7, 51, 6, 50))
