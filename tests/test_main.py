"""Offline checks for local commands and private R2 delivery."""

import contextlib
import io
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from typer.testing import CliRunner

import main
from app.datasets import DATASETS


class CommandTests(unittest.TestCase):
    """Keep local operations isolated from delivery."""

    def test_default_command_needs_no_environment_or_network(self) -> None:
        """Default help never requires bucket credentials."""
        result = subprocess.run(
            [sys.executable, "main.py"],
            env={},
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("--city", result.stdout)
        self.assertIn("--kind", result.stdout)

    def test_explicit_arguments_use_r2_collector(self) -> None:
        """The compatibility entry point forwards the selection and exit code."""
        with patch.object(main, "collect", return_value=1) as collect:
            self.assertEqual(main.main(["--city", "hamburg"]), 1)
        collect.assert_called_once_with(["--city", "hamburg"])

    def test_old_inspection_and_unknown_sources_are_rejected(self) -> None:
        """Removed fetch mode cannot bypass complete R2 delivery."""
        for args in (["--fetch", "hamburg"], ["--city", "unknown"]):
            with (
                self.subTest(args=args),
                contextlib.redirect_stderr(io.StringIO()),
                self.assertRaises(SystemExit) as error,
            ):
                main.main(args)
            self.assertEqual(error.exception.code, 2)

    def test_list(self) -> None:
        """List every dataset without credentials or network access."""
        runner = CliRunner()
        with (
            patch.dict(os.environ, {}, clear=True),
            patch("socket.getaddrinfo", side_effect=AssertionError),
        ):
            table = runner.invoke(main.app, ["list"])
            result = runner.invoke(main.app, ["list", "--json"])
            filtered = runner.invoke(main.app, ["list", "--country", "de", "--json"])
        self.assertEqual(table.exit_code, 0, table.output)
        self.assertIn("de-dortmund-garages", table.stdout)
        self.assertEqual(result.exit_code, 0, result.output)
        rows = json.loads(result.stdout)
        self.assertEqual(len(rows), len(DATASETS))
        states = {row["dataset"]: (row["catalog"], row["observations"]) for row in rows}
        self.assertEqual(states["de-dortmund-pr"], ("local-only", "unsupported"))
        self.assertEqual(states["de-dortmund-garages"], ("enabled", "unsupported"))
        self.assertEqual(states["de-wuppertal-garages"], ("local-only", "local-only"))
        self.assertEqual(states["de-hamburg-pr"], ("enabled", "enabled"))
        self.assertEqual(
            json.loads(filtered.stdout), [r for r in rows if r["country"] == "DE"]
        )

    def test_info(self) -> None:
        """Read source terms and capabilities from the registration offline."""
        with patch("socket.getaddrinfo", side_effect=AssertionError):
            result = CliRunner().invoke(
                main.app, ["info", "--dataset", "de-bielefeld-garages"]
            )
        self.assertEqual(result.exit_code, 0, result.output)
        for value in ("Stadt Bielefeld", "CC-BY-4.0", "local-only", "unsupported"):
            self.assertIn(value, result.stdout)

    def test_compact_list(self) -> None:
        """Keep all registered codes legible on a narrow terminal."""
        result = CliRunner().invoke(
            main.app, ["list", "-c", "DE"], env={"COLUMNS": "48"}
        )
        self.assertEqual(result.exit_code, 0, result.output)
        for dataset in DATASETS.values():
            self.assertEqual(
                dataset.code in result.stdout, dataset.description.country == "DE"
            )
        self.assertNotIn("…", result.stdout)

    def test_suggestions(self) -> None:
        """Suggest exact codes without delivering anything on a typo."""
        with patch("app.delivery.boto3.client") as client:
            result = CliRunner().invoke(main.app, ["collect", "de-koeln"])
        self.assertEqual(result.exit_code, 2)
        self.assertIn("de-koeln-contipark", result.stderr)
        self.assertIn("de-koeln-garages", result.stderr)
        client.assert_not_called()

    def test_installed_command(self) -> None:
        """Run the installed executable outside the repository with short options."""
        snapshot = (
            Path(__file__).resolve().parent
            / "fixtures/nrw/wuppertal/20261229T234144Z.json"
        )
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
        result = subprocess.run(
            [sys.executable, "main.py"],
            env={
                "COMP_WORDS": "main.py validate --dataset de-ko",
                "COMP_CWORD": "3",
                "_MAIN.PY_COMPLETE": "complete_bash",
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
            ["collect", "de-koeln-garages", "--city", "koeln"],
            ["validate", "de-hamburg-pr", "--dataset", "be-gent-parking"],
            ["info"],
            ["list", "--country", "ZZ"],
            ["validate", "--city", "gent", "--kind", "invalid"],
            ["validate", "--dataset", "dortmund"],
            ["collect", "--dataset", "de-dortmund-pr"],
            ["collect", "--dataset", "de-koeln-garages", "--kind", "observations"],
            ["validate", "--city", "koeln", "--kind", "observations"],
            ["validate", "--city", "gent", "--snapshot", "missing.json"],
            ["validate", "--city", "gent", "--dataset", "be-gent-parking"],
            ["collect", "--city", "gent", "--dataset", "de-hamburg-pr"],
            ["collect", "--city", "gent", "--snapshot", "missing.json"],
        ):
            with self.subTest(args=args), patch.dict(os.environ, {}, clear=True):
                result = CliRunner().invoke(main.app, args)
                self.assertEqual(result.exit_code, 2, result.output)
                self.assertIn("Error", result.stderr)

    def test_local_replay(self) -> None:
        """Validate in memory and export both streams with the saved source clock."""
        snapshot = (
            Path(__file__).parent / "fixtures/nrw/wuppertal/20261229T234144Z.json"
        )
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
                        main.main(
                            ["validate", "--dataset", "de-wuppertal-garages", *args]
                        ),
                        0,
                    )
                    write.assert_not_called()
                output = Path(directory) / f"{kind}.json"
                self.assertEqual(
                    main.main(
                        [
                            "export",
                            "--city",
                            "wuppertal",
                            *args,
                            "--output",
                            str(output),
                        ]
                    ),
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
                "--dataset",
                "de-bielefeld-garages",
                "--output",
                str(output),
            ]
            for extra in ([], ["--snapshot", str(snapshot)]):
                with (
                    self.subTest(extra=extra),
                    patch.object(
                        DATASETS["bielefeld"].source,
                        "collect",
                        side_effect=TimeoutError,
                    ),
                ):
                    result = CliRunner().invoke(main.app, [*args, *extra])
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
            self.assertEqual(main.main(["collect", "de-koeln-contipark"]), 0)
            deliver.assert_called_once_with(
                client.return_value, "test", Path("/data"), "koeln-contipark"
            )
