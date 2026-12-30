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
from examples.nrw import read_snapshot
from scheduler import schedule, scheduled_commands

CATALOG_ONLY = {
    "koeln": ("koeln", 31),
    "koeln-contipark": ("contipark", 6),
    "dortmund": ("dortmund", 13),
}
COMMAND = ["/app/.venv/bin/python", "/app/collector.py"]


class StreamTests(unittest.TestCase):
    """Check the registered catalog-only datasets without network access."""

    def test_scheduled_commands(self) -> None:
        """Both Compose commands keep their arguments and per-source isolation."""
        live = {"gent", "hamburg", "amsterdam"}
        self.assertEqual(set(DATASETS), live | CATALOG_ONLY.keys())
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
            patch.dict(DATASETS, {k: DATASETS[k] for k in CATALOG_ONLY}, clear=True),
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
        with patch("collector.boto3.client") as client, patch("sys.stderr"):
            for city in CATALOG_ONLY:
                with self.subTest(city=city), self.assertRaises(SystemExit) as error:
                    collector.main(["--kind", "observations", "--city", city])
                self.assertEqual(error.exception.code, 2)
            client.assert_not_called()

    def test_batch(self) -> None:
        """One-shot observations skip all catalog-only sources."""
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
        """Replay the registered catalogs through the pending file and mock upload."""
        root = Path(__file__).parent / "fixtures/nrw"
        with (
            TemporaryDirectory() as tmp,
            patch("collector.boto3.client") as factory,
            patch("mobidrom.MOBIDROM.parking_collection") as fetch,
        ):
            client = factory.return_value
            for city, (folder, count) in CATALOG_ONLY.items():
                dataset = DATASETS[city]
                snapshot = min((root / folder).glob("*.json"))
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
                self.assertEqual(payload["source_count"], count)
            self.assertEqual(client.put_object.call_count, len(CATALOG_ONLY))
