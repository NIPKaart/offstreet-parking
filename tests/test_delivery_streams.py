"""Check the same stream policy in scheduled and one-shot collection."""

import json
import os
import unittest
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
from unittest.mock import patch

import collector
from app.datasets import DATASETS
from examples.contipark_koeln import DATASET as CONTIPARK
from examples.koeln import DATASET as KOELN
from examples.nrw import read_snapshot
from scheduler import schedule, scheduled_commands

PILOTS = {"koeln": KOELN, "contipark": CONTIPARK}
COMMAND = ["/app/.venv/bin/python", "/app/collector.py"]


class StreamTests(unittest.TestCase):
    """Temporarily register the two catalog pilots without enabling delivery."""

    def test_scheduled_commands(self) -> None:
        """Both Compose commands keep their arguments and per-source isolation."""
        live = {"gent", "hamburg", "amsterdam"}
        with patch.dict(DATASETS, PILOTS):
            for args in ([], ["--kind", "catalog"]):
                command = [*COMMAND, *args]
                self.assertEqual(
                    scheduled_commands(command),
                    {city: [*command, "--city", city] for city in DATASETS},
                )
            for args in (["--kind", "observations"], ["--kind=observations"]):
                command = [*COMMAND, *args]
                self.assertEqual(
                    scheduled_commands(command),
                    {city: [*command, "--city", city] for city in live},
                )

    def test_idle_stream(self) -> None:
        """Wait for shutdown without a child, retry or R2 client."""
        stopped = Event()
        with (
            patch.dict(DATASETS, PILOTS, clear=True),
            patch.object(stopped, "wait") as wait,
            patch("scheduler.run_command") as run,
            patch("collector.boto3.client") as client,
        ):
            args = ["--kind", "observations"]
            commands = scheduled_commands([*COMMAND, *args])
            self.assertEqual(commands, {})
            schedule(commands, 120, 90, stopped)
            wait.assert_called_once_with()
            run.assert_not_called()
            self.assertEqual(collector.main(args), 0)
            client.assert_not_called()

    def test_explicit_rejection(self) -> None:
        """A mistaken single-source request fails before credentials or network."""
        with (
            patch.dict(DATASETS, PILOTS),
            patch("collector.boto3.client") as client,
            patch("sys.stderr"),
            self.assertRaises(SystemExit) as error,
        ):
            collector.main(["--kind", "observations", "--city", "koeln"])
        self.assertEqual(error.exception.code, 2)
        client.assert_not_called()

    def test_batch(self) -> None:
        """One-shot observations skip both pilots while catalogs include them."""
        with (
            patch.dict(DATASETS, PILOTS),
            patch.dict(
                os.environ,
                {
                    "R2_ENDPOINT": "https://example.test",
                    "R2_BUCKET": "test",
                    "AWS_ACCESS_KEY_ID": "test",
                    "AWS_SECRET_ACCESS_KEY": "test",
                },
            ),
            patch("collector.boto3.client"),
            patch("collector.deliver_observations") as observe,
            patch("collector.run_once") as catalog,
        ):
            self.assertEqual(collector.main(["--kind", "observations"]), 0)
            self.assertEqual(
                [c.args[-1] for c in observe.call_args_list],
                ["gent", "hamburg", "amsterdam"],
            )
            catalog.assert_not_called()
            self.assertEqual(collector.main([]), 0)
            self.assertEqual(
                [c.args[-1] for c in catalog.call_args_list], list(DATASETS)
            )

    def test_catalog_delivery(self) -> None:
        """Replay the actual pilots through the pending file and mock upload."""
        root = Path(__file__).parent / "fixtures/nrw"
        with (
            patch.dict(DATASETS, PILOTS),
            TemporaryDirectory() as tmp,
            patch("collector.boto3.client") as factory,
            patch("mobidrom.MOBIDROM.parking_collection") as fetch,
        ):
            client = factory.return_value
            for city, dataset in PILOTS.items():
                snapshot = min((root / city).glob("*.json"))
                fetch.return_value = read_snapshot(
                    snapshot,
                    dataset.source().garages.feed,
                    datetime.fromisoformat(snapshot.stem),
                )
                key = collector.run_once(client, "test", Path(tmp), city)
                self.assertTrue(key.startswith(f"offstreet/{dataset.code}/"))
                body = client.put_object.call_args.kwargs["Body"]
                self.assertEqual(
                    body, (Path(tmp) / dataset.code / "last.json").read_bytes()
                )
                payload = json.loads(body)
                self.assertEqual(payload["format"], "nipkaart-offstreet-catalog-3")
                self.assertEqual(payload["source_count"], 31 if city == "koeln" else 6)
            self.assertEqual(client.put_object.call_count, 2)
