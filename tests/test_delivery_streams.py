"""Check the same stream policy in scheduled and one-shot collection."""

import os
import sys
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import MagicMock, patch

from aiohttp import ClientResponseError
from botocore.exceptions import ClientError
from typer.testing import CliRunner

from app import delivery
from app.cli import app
from app.datasets import DATASETS, Dataset, register
from app.records import SourceError, capacity
from app.scheduler import Shutdown, schedule, scheduled_commands

# Observation delivery still requires explicit review.
OBSERVATIONS = ("be-gent-parking", "nl-amsterdam-garages")
COMMAND = str(Path(sys.executable).with_name("offstreet"))


class StreamTests(unittest.TestCase):
    """Check the delivery policy without network access."""

    def test_failure_reason(self) -> None:
        """Show the validation site or R2 status without untrusted messages."""
        try:
            capacity(-12345)
        except ValueError as error:
            reason = delivery.failure_reason(error)
            self.assertIn("ValueError in app.records.capacity:", reason)
            self.assertNotIn("-12345", reason)
        else:
            self.fail("Negative capacity accepted")

        denied = ClientError({"ResponseMetadata": {"HTTPStatusCode": 403}}, "PutObject")
        self.assertEqual(delivery.failure_reason(denied), "ClientError, HTTP 403")

    def test_scheduled_commands(self) -> None:
        """Both Compose commands keep their arguments and per-source isolation."""
        catalogs = [
            code for code, dataset in DATASETS.items() if dataset.admission == "active"
        ]
        for kind, codes in (("catalog", catalogs), ("observations", OBSERVATIONS)):
            self.assertEqual(
                scheduled_commands(kind),
                {code: [COMMAND, "collect", code, "--kind", kind] for code in codes},
            )

    def test_inactive_streams(self) -> None:
        """Block manual delivery and retries before file, source or R2 access."""
        gent = DATASETS["be-gent-parking"]
        candidate = Dataset(
            gent.code,
            gent.selection,
            gent.source,
            gent.description,
            observations_enabled=True,
        )
        self.assertEqual(candidate.admission, "candidate")
        client = MagicMock()
        with patch.dict(DATASETS, {candidate.code: candidate}):
            for code in (candidate.code, "de-hamburg-pr"):
                for kind in ("catalog", "observations"):
                    self.assertNotIn(code, scheduled_commands(kind))
                    result = CliRunner().invoke(app, ["collect", code, "--kind", kind])
                    self.assertIn("disabled", result.output)
                with self.assertRaisesRegex(SourceError, "disabled"):
                    delivery.run_once(client, "test", MagicMock(), code)
                with self.assertRaisesRegex(SourceError, "disabled"):
                    delivery.deliver_observations(client, "test", code)
        self.assertFalse(client.mock_calls)

    def test_observations_are_opt_in(self) -> None:
        """A local observation adapter cannot upload without explicit opt-in."""
        dataset = DATASETS["de-duesseldorf-garages"]
        with (
            patch("app.delivery.collect_observations") as observe,
            self.assertRaises(SourceError),
        ):
            delivery.deliver_observations(MagicMock(), "test", dataset.code)
        observe.assert_not_called()
        with self.assertRaises(ValueError):
            replace(DATASETS["de-koeln-garages"], observations_enabled=True)
        with self.assertRaisesRegex(ValueError, "Duplicate dataset code"):
            register(dataset, dataset)

    def test_idle_stream(self) -> None:
        """Wait for shutdown without a child, retry or R2 client."""
        stopped = Shutdown()
        with (
            patch.dict(DATASETS, {}, clear=True),
            patch.object(stopped, "wait") as wait,
            patch("app.scheduler.run_command") as run,
            patch("app.delivery.boto3.client") as client,
        ):
            commands = scheduled_commands("observations")
            self.assertEqual(commands, {})
            schedule(commands, 120, 90, stopped)
            wait.assert_called_once_with()
            run.assert_not_called()
            client.assert_not_called()

    def test_scheduler_isolates_failed_delivery(self) -> None:
        """Run real CLI parsing per child and continue after failed Gent delivery."""
        stopped = Shutdown()
        results = []
        failure = SourceError("private source")
        failure.__cause__ = ClientResponseError(
            MagicMock(), (), status=503, message="private response"
        )

        def execute(command: list[str], _timeout: int, _stopped: Shutdown) -> bool:
            result = CliRunner().invoke(app, command[1:])
            if result.exit_code:
                self.assertIn(
                    "be-gent-parking observations failed "
                    "(ClientResponseError, HTTP 503",
                    result.output,
                )
                self.assertNotIn("private", result.output)
            results.append(result.exit_code)
            return result.exit_code == 0

        with (
            patch.dict(
                os.environ,
                {
                    "R2_ENDPOINT": "https://example.test",
                    "R2_BUCKET": "test",
                    "AWS_ACCESS_KEY_ID": "test",
                    "AWS_SECRET_ACCESS_KEY": "test",
                },
            ),
            patch("app.delivery.boto3.client"),
            patch(
                "app.delivery.deliver_observations",
                side_effect=[failure, "ams-key"],
            ) as observe,
            patch("app.scheduler.run_command", side_effect=execute),
            patch.object(stopped, "wait", side_effect=stopped.stop),
            self.assertLogs("app.scheduler", level="ERROR") as logs,
        ):
            schedule(scheduled_commands("observations"), 120, 90, stopped)
        self.assertEqual(results, [1, 0])
        self.assertIn("be-gent-parking", logs.output[0])
        self.assertEqual(
            [call.args[-1] for call in observe.call_args_list],
            list(OBSERVATIONS),
        )
