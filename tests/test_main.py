"""Offline checks for local commands and private R2 delivery."""

import json
import os
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from mobidrom import ParkingFeed
from typer.testing import CliRunner

from app.cli import app
from app.datasets import DATASETS
from tests.samples import PUBLICATIONS


class CommandTests(unittest.TestCase):
    """Keep local operations isolated from delivery."""

    def test_default_command_needs_no_environment_or_network(self) -> None:
        """Default help never requires bucket credentials."""
        result = subprocess.run(  # noqa: S603 - installed command
            [str(Path(sys.executable).with_name("offstreet"))],
            env={},
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("schedule", result.stdout)
        self.assertIn("collect", result.stdout)

    def test_list(self) -> None:
        """List every dataset without credentials or network access."""
        runner = CliRunner()
        with (
            patch.dict(os.environ, {}, clear=True),
            patch("socket.getaddrinfo", side_effect=AssertionError),
        ):
            table = runner.invoke(app, ["list"])
            result = runner.invoke(app, ["list", "--json"])
            filtered = runner.invoke(app, ["list", "--country", "de", "--json"])
        self.assertEqual(table.exit_code, 0, table.output)
        self.assertIn("de-dortmund-garages", table.stdout)
        self.assertEqual(result.exit_code, 0, result.output)
        rows = json.loads(result.stdout)
        self.assertEqual(len(rows), len(DATASETS))
        states = {row["dataset"]: (row["catalog"], row["observations"]) for row in rows}
        self.assertEqual(states["de-dortmund-garages"], ("enabled", "unsupported"))
        self.assertEqual(states["de-wuppertal-garages"], ("enabled", "local-only"))
        self.assertEqual(states["de-hamburg-pr"], ("rejected", "rejected"))
        self.assertEqual(
            json.loads(filtered.stdout), [r for r in rows if r["country"] == "DE"]
        )

    def test_rejected_source(self) -> None:
        """A rejected dataset must not fetch through local CLI commands."""
        for command in ("validate", "export"):
            args = [command, "de-hamburg-pr"]
            if command == "export":
                args.extend(["--output", "unused.json"])
            with patch("app.cli.prepare") as prepare:
                result = CliRunner().invoke(app, args)
                self.assertIn("rejected", result.output)
                prepare.assert_not_called()

    def test_info(self) -> None:
        """Read source terms and capabilities from the registration offline."""
        with patch("socket.getaddrinfo", side_effect=AssertionError):
            result = CliRunner().invoke(app, ["info", "de-bielefeld-garages"])
        self.assertEqual(result.exit_code, 0, result.output)
        for value in ("Stadt Bielefeld", "CC-BY-4.0", "enabled", "unsupported"):
            self.assertIn(value, result.stdout)

    def test_compact_list(self) -> None:
        """Keep all registered codes legible on a narrow terminal."""
        result = CliRunner().invoke(app, ["list", "-c", "DE"], env={"COLUMNS": "48"})
        self.assertEqual(result.exit_code, 0, result.output)
        for dataset in DATASETS.values():
            self.assertEqual(
                dataset.code in result.stdout, dataset.description.country == "DE"
            )
        self.assertNotIn("…", result.stdout)

    def test_suggestions(self) -> None:
        """Suggest exact codes without delivering anything on a typo."""
        with patch("app.delivery.boto3.client") as client:
            result = CliRunner().invoke(app, ["collect", "de-koeln"])
        self.assertEqual(result.exit_code, 2)
        self.assertIn("de-koeln-contipark", result.stderr)
        self.assertIn("de-koeln-garages", result.stderr)
        client.assert_not_called()

    def test_installed_command(self) -> None:
        """Run the installed executable outside the repository with short options."""
        snapshot = PUBLICATIONS[ParkingFeed.PARKING_WUPPERTAL].resolve()
        with TemporaryDirectory() as directory:
            result = subprocess.run(  # noqa: S603 - fixed arguments and venv script
                [
                    str(Path(sys.executable).with_name("offstreet")),
                    "export",
                    "de-wuppertal-garages",
                    "-k",
                    "observations",
                    "--snapshot",
                    str(snapshot),
                    "-o",
                    "output.json",
                ],
                cwd=directory,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            payload = json.loads((Path(directory) / "output.json").read_bytes())
            self.assertEqual(payload["dataset"], "de-wuppertal-garages")
            self.assertEqual(payload["fetched_at"], "2026-12-29T23:41:44Z")

    def test_completion(self) -> None:
        """Complete the two distinct Köln codes through Typer's shell interface."""
        result = subprocess.run(  # noqa: S603 - installed command
            [str(Path(sys.executable).with_name("offstreet"))],
            env={
                "COMP_WORDS": "offstreet validate de-ko",
                "COMP_CWORD": "2",
                "_OFFSTREET_COMPLETE": "complete_bash",
            },
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            result.stdout.splitlines(), ["de-koeln-contipark", "de-koeln-garages"]
        )

    def test_invalid_selection(self) -> None:
        """Reject conflicting, unsupported or disabled requests before any I/O."""
        for args in (
            ["collect"],
            ["info"],
            ["list", "--country", "ZZ"],
            ["validate", "be-gent-parking", "--kind", "invalid"],
            ["validate", "dortmund"],
            ["collect", "de-wuppertal-garages", "--kind", "observations"],
            ["collect", "de-koeln-garages", "--kind", "observations"],
            ["validate", "de-koeln-garages", "--kind", "observations"],
            ["validate", "be-gent-parking", "--snapshot", "missing.json"],
            ["collect", "be-gent-parking", "--snapshot", "missing.json"],
            ["collect", "--city", "gent"],
            ["info", "--dataset", "de-hamburg-pr"],
        ):
            with self.subTest(args=args), patch.dict(os.environ, {}, clear=True):
                result = CliRunner().invoke(app, args)
                self.assertEqual(result.exit_code, 2, result.output)
                self.assertIn("Error", result.stderr)

    def test_local_replay(self) -> None:
        """Validate in memory and export both streams with the saved source clock."""
        snapshot = PUBLICATIONS[ParkingFeed.PARKING_WUPPERTAL].resolve()
        with (
            TemporaryDirectory() as directory,
            patch("app.delivery.boto3.client", side_effect=AssertionError),
            patch("app.providers.mobidrom.MOBIDROM", side_effect=AssertionError),
        ):
            for kind, field in (
                ("catalog", "retrieved_at"),
                ("observations", "fetched_at"),
            ):
                args = ["--kind", kind, "--snapshot", str(snapshot)]
                with patch("app.local.write_payload") as write:
                    self.assertEqual(
                        CliRunner()
                        .invoke(app, ["validate", "de-wuppertal-garages", *args])
                        .exit_code,
                        0,
                    )
                    write.assert_not_called()
                output = Path(directory) / f"{kind}.json"
                self.assertEqual(
                    CliRunner()
                    .invoke(
                        app,
                        [
                            "export",
                            "de-wuppertal-garages",
                            *args,
                            "--output",
                            str(output),
                        ],
                    )
                    .exit_code,
                    0,
                )
                data = json.loads(output.read_bytes())
                self.assertEqual(data["dataset"], "de-wuppertal-garages")
                self.assertEqual(data[field], "2026-12-29T23:41:44Z")

    def test_export_failure(self) -> None:
        """Leave the previous export intact on timeout or broken replay."""
        with TemporaryDirectory() as directory:
            output = Path(directory) / "catalog.json"
            output.write_bytes(b"last good")
            snapshot = Path(directory) / "20261229T234144Z.json"
            snapshot.write_bytes(b"{")
            args = [
                "export",
                "de-bielefeld-garages",
                "--output",
                str(output),
            ]
            for extra in ([], ["--snapshot", str(snapshot)]):
                with (
                    self.subTest(extra=extra),
                    patch.object(
                        DATASETS["de-bielefeld-garages"].source,
                        "collect",
                        side_effect=TimeoutError,
                    ),
                ):
                    result = CliRunner().invoke(app, [*args, *extra])
                self.assertEqual(result.exit_code, 1, result.output)
                self.assertIn("failed" if extra else "timed out", result.stderr)
                self.assertEqual(output.read_bytes(), b"last good")

    def test_collect_by_code(self) -> None:
        """Resolve the exact Köln selection before entering the delivery path."""
        env = {
            "R2_ENDPOINT": "https://example.org",
            "R2_BUCKET": "test",
            "AWS_ACCESS_KEY_ID": "test",
            "AWS_SECRET_ACCESS_KEY": "test",
        }
        with (
            patch.dict(os.environ, env),
            patch("app.delivery.boto3.client") as client,
            patch("app.delivery.run_once") as deliver,
        ):
            self.assertEqual(
                CliRunner().invoke(app, ["collect", "de-koeln-contipark"]).exit_code, 0
            )
            deliver.assert_called_once_with(
                client.return_value, "test", Path("/data"), "de-koeln-contipark"
            )
