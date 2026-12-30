"""Check the same stream policy in scheduled and one-shot collection."""

import json
import os
import sys
import unittest
from dataclasses import replace
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from typer.testing import CliRunner

from app import delivery
from app.cli import app
from app.datasets import DATASETS, Dataset, register
from app.records import SourceError
from app.scheduler import Shutdown, schedule, scheduled_commands
from examples.nrw import read_snapshot

CATALOG_ONLY = {
    "de-koeln-garages": ("koeln", 31),
    "de-koeln-contipark": ("contipark", 6),
    "de-dortmund-garages": ("dortmund", 13),
}
LOCAL = {
    "de-duesseldorf-garages",
    "de-wuppertal-garages",
    "de-bielefeld-garages",
    "de-dortmund-pr",
}
CATALOGS = ["be-gent-parking", "de-hamburg-pr", "nl-amsterdam-garages", *CATALOG_ONLY]
COMMAND = str(Path(sys.executable).with_name("offstreet"))


class StreamTests(unittest.TestCase):
    """Check the registered catalog-only datasets without network access."""

    def test_scheduled_commands(self) -> None:
        """Both Compose commands keep their arguments and per-source isolation."""
        live = {"be-gent-parking", "de-hamburg-pr", "nl-amsterdam-garages"}
        self.assertEqual(set(DATASETS), set(CATALOGS) | LOCAL)
        for kind, codes in (("catalog", CATALOGS), ("observations", live)):
            self.assertEqual(
                scheduled_commands(kind),
                {code: [COMMAND, "collect", code, "--kind", kind] for code in codes},
            )

    def test_delivery_is_opt_in(self) -> None:
        """Local observation support alone must never start delivery."""
        base = DATASETS["be-gent-parking"]
        catalog = DATASETS["de-koeln-garages"]
        local = Dataset(
            catalog.code, catalog.selection, catalog.source, catalog.description
        )
        self.assertFalse(local.catalog_enabled)
        self.assertFalse(local.observations_enabled)
        with self.assertRaises(ValueError):
            replace(local, catalog_enabled=True, observations_enabled=True)
        with self.assertRaises(ValueError):
            replace(base, catalog_enabled=False)
        self.assertEqual(
            {key for key in LOCAL if DATASETS[key].supports_observations},
            {"de-duesseldorf-garages", "de-wuppertal-garages"},
        )
        with self.assertRaisesRegex(ValueError, "Duplicate dataset code"):
            register(base, base)

    def test_local_only_registry(self) -> None:
        """An all-local registry leaves both services idle without credentials."""
        local = {code: DATASETS[code] for code in LOCAL}
        with (
            patch.dict(DATASETS, local, clear=True),
            patch("app.delivery.boto3.client") as client,
        ):
            for kind in ("catalog", "observations"):
                self.assertEqual(scheduled_commands(kind), {})
                for code in LOCAL:
                    result = CliRunner().invoke(app, ["collect", code, "--kind", kind])
                    self.assertEqual(result.exit_code, 2)
            client.assert_not_called()

    def test_disabled_delivery_keeps_pending(self) -> None:
        """Guard direct delivery calls as well as scheduled commands."""
        with (
            TemporaryDirectory() as tmp,
            patch("app.delivery.boto3.client") as factory,
            patch("app.delivery.export_dataset") as export,
            patch("app.delivery.collect_observations") as observe,
        ):
            code = "de-duesseldorf-garages"
            client = factory.return_value
            directory = Path(tmp) / DATASETS[code].code
            with self.assertRaises(SourceError):
                delivery.run_once(client, "test", Path(tmp), code)
            self.assertFalse(directory.exists())
            directory.mkdir()
            pending = directory / "pending.json"
            pending.write_bytes(b"untouched")
            with self.assertRaises(SourceError):
                delivery.upload(client, "test", pending, code)
            with self.assertRaises(SourceError):
                delivery.deliver_observations(client, "test", code)
            self.assertEqual(pending.read_bytes(), b"untouched")
            client.put_object.assert_not_called()
            export.assert_not_called()
            observe.assert_not_called()

    def test_idle_stream(self) -> None:
        """Wait for shutdown without a child, retry or R2 client."""
        stopped = Shutdown()
        with (
            patch.dict(DATASETS, {k: DATASETS[k] for k in CATALOG_ONLY}, clear=True),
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
        """Run real CLI parsing per child and continue after failed Hamburg delivery."""
        stopped = Shutdown()
        results = []

        def execute(command: list[str], _timeout: int, _stopped: Shutdown) -> bool:
            result = CliRunner().invoke(app, command[1:])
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
                side_effect=["gent-key", SourceError("offline"), "ams-key"],
            ) as observe,
            patch("app.scheduler.run_command", side_effect=execute),
            patch.object(stopped, "wait", side_effect=stopped.stop),
            self.assertLogs("app.scheduler", level="ERROR") as logs,
        ):
            schedule(scheduled_commands("observations"), 120, 90, stopped)
        self.assertEqual(results, [0, 1, 0])
        self.assertIn("de-hamburg-pr", logs.output[0])
        self.assertEqual(
            [call.args[-1] for call in observe.call_args_list],
            ["be-gent-parking", "de-hamburg-pr", "nl-amsterdam-garages"],
        )

    def test_catalog_delivery(self) -> None:
        """Replay the registered catalogs through the pending file and mock upload."""
        root = Path(__file__).parent / "fixtures/nrw"
        with (
            TemporaryDirectory() as tmp,
            patch("app.delivery.boto3.client") as factory,
            patch("mobidrom.MOBIDROM.parking_collection") as fetch,
        ):
            client = factory.return_value
            for code, (folder, count) in CATALOG_ONLY.items():
                dataset = DATASETS[code]
                snapshot = min((root / folder).glob("*.json"))
                fetch.return_value = read_snapshot(
                    snapshot,
                    dataset.source().selection.feed,
                    datetime.fromisoformat(snapshot.stem),
                )
                key = delivery.run_once(client, "test", Path(tmp), code)
                self.assertTrue(key.startswith(f"offstreet/{dataset.code}/"))
                body = client.put_object.call_args.kwargs["Body"]
                self.assertEqual(
                    body, (Path(tmp) / dataset.code / "last.json").read_bytes()
                )
                payload = json.loads(body)
                self.assertEqual(payload["format"], "nipkaart-offstreet-catalog-3")
                self.assertEqual(payload["source_count"], count)
            self.assertEqual(client.put_object.call_count, len(CATALOG_ONLY))
