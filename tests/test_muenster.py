"""Münster garage selection and general availability."""

import os
from contextlib import nullcontext
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import IsolatedAsyncioTestCase
from unittest.mock import patch

from muenster import ODPMuensterError, StadtMuenster

from app.adapters.germany.muenster import Municipality, observation, request_slot
from app.records import SourceError
from tests.samples import muenster_garage


class MuensterTests(IsolatedAsyncioTestCase):
    """Keep ambiguous identities and misleading counts out of delivery."""

    def test_concurrent_requests(self) -> None:
        """An active request keeps the lock even after its minute expires."""
        with (
            TemporaryDirectory() as state,
            patch.dict(os.environ, XDG_STATE_HOME=state),
        ):
            with request_slot():
                os.utime(Path(state) / "offstreet/muenster.last", (0, 0))
                with self.assertRaises(BlockingIOError), request_slot():
                    self.fail("Concurrent request allowed")
            with (
                self.assertRaisesRegex(SourceError, "one request per minute"),
                request_slot(),
            ):
                self.fail("Early retry allowed")

    async def test_garage_selection(self) -> None:
        """Both streams use the same IDs without deduplicating by name."""
        row = muenster_garage()
        rows = [
            row,
            replace(row, garage_id="3", parking_type="Parkplatz"),
            replace(row, garage_id="18", ref_name="PP Hafenmarkt"),
            replace(row, garage_id="10"),
        ]
        with (
            patch("app.adapters.germany.muenster.request_slot", nullcontext),
            patch.object(StadtMuenster, "garages", return_value=rows),
        ):
            for collect in (Municipality().collect, Municipality().observe):
                result = await collect()
                self.assertEqual(
                    [r["external_id"] for r in result.records], ["10", "13"]
                )

    async def test_reject_incomplete_layer(self) -> None:
        """Keep package failures visible before any filtering."""
        with (
            TemporaryDirectory() as state,
            patch.dict(os.environ, XDG_STATE_HOME=state),
        ):
            with (
                patch.object(
                    StadtMuenster, "garages", side_effect=ODPMuensterError
                ) as fetch,
                self.assertRaisesRegex(SourceError, "retrieval failed"),
            ):
                await Municipality().collect()
            with self.assertRaisesRegex(SourceError, "one request per minute"):
                await Municipality().observe()
            fetch.assert_awaited_once()

    def test_operator_status(self) -> None:
        """Closed and full are distinct even when the counter is misleading."""
        row = muenster_garage()
        for state, status, free in (
            ("geschlossen", "closed", 287),
            ("besetzt", "full", 0),
        ):
            record = observation(replace(row, status=state, free_space=free))
            self.assertEqual(record["status"], status)
            self.assertIsNone(record["available"])

    def test_unreliable_measurements(self) -> None:
        """Never turn a failed or undated reading into current availability."""
        row = muenster_garage()
        for invalid in (
            replace(row, free_space=300),
            replace(row, total_capacity=None),
            replace(row, updated_at=None),
            replace(row, status="Störung"),
        ):
            self.assertEqual(observation(invalid)["source_state"], "error")
