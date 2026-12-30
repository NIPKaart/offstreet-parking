"""Check the same stream policy in scheduled and one-shot collection."""

import json
import os
import unittest
from dataclasses import replace
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
from unittest.mock import patch

import collector
from app import delivery
from app.datasets import DATASETS, Dataset
from app.records import SourceError
from examples.nrw import read_snapshot
from scheduler import schedule, scheduled_commands

CATALOG_ONLY = {
    "koeln": ("koeln", 31),
    "koeln-contipark": ("contipark", 6),
    "dortmund": ("dortmund", 13),
}
LOCAL = {"duesseldorf", "wuppertal", "bielefeld", "dortmund-pr"}
CATALOGS = ["gent", "hamburg", "amsterdam", *CATALOG_ONLY]
COMMAND = ["/app/.venv/bin/python", "/app/collector.py"]


class StreamTests(unittest.TestCase):
    """Check the registered catalog-only datasets without network access."""

    def test_scheduled_commands(self) -> None:
        """Both Compose commands keep their arguments and per-source isolation."""
        live = {"gent", "hamburg", "amsterdam"}
        self.assertEqual(set(DATASETS), set(CATALOGS) | LOCAL)
        for args in ([], ["--kind", "catalog"]):
            command = [*COMMAND, *args]
            self.assertEqual(
                scheduled_commands(command),
                {city: [*command, "--city", city] for city in CATALOGS},
            )
        for args in (["--kind", "observations"], ["--kind=observations"]):
            command = [*COMMAND, *args]
            self.assertEqual(
                scheduled_commands(command),
                {city: [*command, "--city", city] for city in live},
            )

    def test_delivery_is_opt_in(self) -> None:
        """Local observation support alone must never start delivery."""
        base = DATASETS["gent"]
        catalog = DATASETS["koeln"]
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
            {"duesseldorf", "wuppertal"},
        )
        self.assertEqual(len({d.code for d in DATASETS.values()}), len(DATASETS))

    def test_local_only_registry(self) -> None:
        """An all-local registry leaves both services idle without credentials."""
        local = {city: DATASETS[city] for city in LOCAL}
        with (
            patch.dict(DATASETS, local, clear=True),
            patch("app.delivery.boto3.client") as client,
        ):
            for kind in ("catalog", "observations"):
                args = ["--kind", kind]
                self.assertEqual(scheduled_commands([*COMMAND, *args]), {})
                self.assertEqual(collector.main(args), 0)
                for city in LOCAL:
                    with patch("sys.stderr"), self.assertRaises(SystemExit) as error:
                        collector.main([*args, "--city", city])
                    self.assertEqual(error.exception.code, 2)
            client.assert_not_called()

    def test_disabled_delivery_keeps_pending(self) -> None:
        """Guard direct delivery calls as well as scheduled commands."""
        with (
            TemporaryDirectory() as tmp,
            patch("app.delivery.boto3.client") as factory,
            patch("app.delivery.export_dataset") as export,
            patch("app.delivery.collect_observations") as observe,
        ):
            city = "duesseldorf"
            client = factory.return_value
            directory = Path(tmp) / DATASETS[city].code
            with self.assertRaises(SourceError):
                delivery.run_once(client, "test", Path(tmp), city)
            self.assertFalse(directory.exists())
            directory.mkdir()
            pending = directory / "pending.json"
            pending.write_bytes(b"untouched")
            with self.assertRaises(SourceError):
                delivery.upload(client, "test", pending, city)
            with self.assertRaises(SourceError):
                delivery.deliver_observations(client, "test", city)
            self.assertEqual(pending.read_bytes(), b"untouched")
            client.put_object.assert_not_called()
            export.assert_not_called()
            observe.assert_not_called()

    def test_idle_stream(self) -> None:
        """Wait for shutdown without a child, retry or R2 client."""
        stopped = Event()
        with (
            patch.dict(DATASETS, {k: DATASETS[k] for k in CATALOG_ONLY}, clear=True),
            patch.object(stopped, "wait") as wait,
            patch("scheduler.run_command") as run,
            patch("app.delivery.boto3.client") as client,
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
        with patch("app.delivery.boto3.client") as client, patch("sys.stderr"):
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
            patch("app.delivery.boto3.client"),
            patch("app.delivery.deliver_observations") as observe,
            patch("app.delivery.run_once") as catalog,
        ):
            self.assertEqual(collector.main(["--kind", "observations"]), 0)
            self.assertEqual(
                [c.args[-1] for c in observe.call_args_list],
                ["gent", "hamburg", "amsterdam"],
            )
            catalog.assert_not_called()
            self.assertEqual(collector.main([]), 0)
            self.assertEqual([c.args[-1] for c in catalog.call_args_list], CATALOGS)

    def test_catalog_delivery(self) -> None:
        """Replay the registered catalogs through the pending file and mock upload."""
        root = Path(__file__).parent / "fixtures/nrw"
        with (
            TemporaryDirectory() as tmp,
            patch("app.delivery.boto3.client") as factory,
            patch("mobidrom.MOBIDROM.parking_collection") as fetch,
        ):
            client = factory.return_value
            for city, (folder, count) in CATALOG_ONLY.items():
                dataset = DATASETS[city]
                snapshot = min((root / folder).glob("*.json"))
                fetch.return_value = read_snapshot(
                    snapshot,
                    dataset.source().selection.feed,
                    datetime.fromisoformat(snapshot.stem),
                )
                key = delivery.run_once(client, "test", Path(tmp), city)
                self.assertTrue(key.startswith(f"offstreet/{dataset.code}/"))
                body = client.put_object.call_args.kwargs["Body"]
                self.assertEqual(
                    body, (Path(tmp) / dataset.code / "last.json").read_bytes()
                )
                payload = json.loads(body)
                self.assertEqual(payload["format"], "nipkaart-offstreet-catalog-3")
                self.assertEqual(payload["source_count"], count)
            self.assertEqual(client.put_object.call_count, len(CATALOG_ONLY))
