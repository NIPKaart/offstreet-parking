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
        with (
            patch.dict(os.environ, {}, clear=True),
            patch("socket.getaddrinfo", side_effect=AssertionError),
            contextlib.redirect_stdout(io.StringIO()) as output,
        ):
            self.assertEqual(main.main(["list"]), 0)
        rows = output.getvalue().splitlines()[1:]
        self.assertEqual(len(rows), len(DATASETS))
        self.assertIn("de-dortmund-pr\tdortmund-pr\tlocal-only\tunsupported", rows)
        self.assertIn("de-dortmund-garages\tdortmund\tenabled\tunsupported", rows)
        self.assertIn("de-wuppertal-garages\twuppertal\tlocal-only\tlocal-only", rows)
        self.assertIn("de-hamburg-pr\thamburg\tenabled\tenabled", rows)

    def test_invalid_selection(self) -> None:
        """Reject conflicting, unsupported or disabled requests before any I/O."""
        for args in (
            ["collect"],
            ["validate", "--dataset", "dortmund"],
            ["collect", "--dataset", "de-dortmund-pr"],
            ["collect", "--dataset", "de-koeln-garages", "--kind", "observations"],
            ["validate", "--city", "koeln", "--kind", "observations"],
            ["validate", "--city", "gent", "--snapshot", "missing.json"],
            ["validate", "--city", "gent", "--dataset", "be-gent-parking"],
            ["collect", "--city", "gent", "--dataset", "de-hamburg-pr"],
            ["collect", "--city", "gent", "--snapshot", "missing.json"],
        ):
            with (
                self.subTest(args=args),
                patch.dict(os.environ, {}, clear=True),
                contextlib.redirect_stderr(io.StringIO()) as stderr,
                self.assertRaises(SystemExit) as error,
            ):
                main.main(args)
            self.assertEqual(error.exception.code, 2)
            self.assertIn("error:", stderr.getvalue())

    def test_local_replay(self) -> None:
        """Validate in memory and export both streams with the saved source clock."""
        snapshot = (
            Path(__file__).parent / "fixtures/nrw/wuppertal/20261229T234144Z.json"
        )
        with (
            TemporaryDirectory() as directory,
            patch("collector.boto3.client", side_effect=AssertionError),
            patch("app.providers.mobidrom.MOBIDROM", side_effect=AssertionError),
        ):
            for kind, field in (
                ("catalog", "retrieved_at"),
                ("observations", "fetched_at"),
            ):
                args = ["--kind", kind, "--snapshot", str(snapshot)]
                with patch("export.write_payload") as write:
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
                    contextlib.redirect_stderr(io.StringIO()) as stderr,
                    self.assertRaises(SystemExit) as error,
                ):
                    main.main([*args, *extra])
                self.assertEqual(error.exception.code, 1)
                self.assertIn("failed" if extra else "timed out", stderr.getvalue())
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
            patch("collector.boto3.client") as client,
            patch("collector.run_once") as deliver,
        ):
            self.assertEqual(
                main.main(["collect", "--dataset", "de-koeln-contipark"]), 0
            )
            deliver.assert_called_once_with(
                client.return_value, "test", Path("/data"), "koeln-contipark"
            )
