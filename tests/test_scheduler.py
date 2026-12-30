"""Exercise serial execution, failure recovery and bounded shutdown."""

from __future__ import annotations

import fcntl
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import yaml
from typer.testing import CliRunner

from app.cli import app
from app.scheduler import Shutdown, run_command, schedule


class SchedulerTests(unittest.TestCase):
    """Verify process behavior rather than duplicating the source tests."""

    def test_compose_commands(self) -> None:
        """Exercise both service commands against Typer with the volume mounted."""
        root = Path(__file__).parents[1]
        services = yaml.safe_load((root / "compose.yaml").read_text())["services"]
        self.assertIn(
            'ENTRYPOINT ["/app/.venv/bin/offstreet"]', (root / "Dockerfile").read_text()
        )
        for name, kind, variable, interval, timeout, lock in (
            (
                "collector",
                "catalog",
                "COLLECTOR_INTERVAL_SECONDS",
                86400,
                300,
                "scheduler.lock",
            ),
            (
                "observations",
                "observations",
                "OBSERVATION_INTERVAL_SECONDS",
                120,
                90,
                "observations-scheduler.lock",
            ),
        ):
            service = services[name]
            self.assertIn("collector-data:/data", service["volumes"])
            placeholder = f"${{{variable}:-{interval}}}"
            self.assertIn(placeholder, service["command"])
            args = [
                arg.replace(placeholder, str(interval)) for arg in service["command"]
            ]
            with self.subTest(service=name), patch("app.cli.run_scheduler") as start:
                result = CliRunner().invoke(app, args)
                self.assertEqual(result.exit_code, 0, result.output)
                start.assert_called_once_with(
                    kind, interval, timeout, Path("/data") / lock
                )

    def test_shutdown_entering_wait(self) -> None:
        """Handle termination as both idle and scheduled waits begin."""
        for delay in (None, 86400):
            stopped = Shutdown()
            with patch("app.scheduler.sleep", side_effect=stopped.stop) as pause:
                stopped.wait(delay)
            self.assertTrue(stopped.requested)
            pause.assert_called_once_with(1.0)

    def test_child_exit_status(self) -> None:
        """A failed finite command is not reported as successful."""
        self.assertTrue(run_command([sys.executable, "-c", "pass"], 5, Shutdown()))
        self.assertFalse(
            run_command([sys.executable, "-c", "raise SystemExit(1)"], 5, Shutdown()),
        )

    def test_deadline_and_shutdown_stop_child(self) -> None:
        """A hanging collector cannot block its scheduler indefinitely."""
        for stop_before_start in (False, True):
            with self.subTest(stop_before_start=stop_before_start):
                stopped = Shutdown()
                if stop_before_start:
                    stopped.stop()
                self.assertFalse(
                    run_command(
                        [sys.executable, "-c", "import time; time.sleep(60)"],
                        1,
                        stopped,
                    ),
                )

    def test_shutdown_does_not_log_failure_or_wait(self) -> None:
        """An intentional stop during a run exits quietly without scheduling a retry."""
        stopped = Shutdown()

        def stop_during_run(*_args: object) -> bool:
            stopped.stop()
            return False

        with (
            patch("app.scheduler.run_command", side_effect=stop_during_run),
            patch.object(stopped, "wait") as wait,
            self.assertNoLogs("app.scheduler", level="WARNING"),
        ):
            schedule({"example": ["collector"]}, 600, 10, stopped)
            wait.assert_not_called()

    def test_stopping_child_does_not_warn(self) -> None:
        """Intentional child termination must not look like a deadline failure."""
        stopped = Shutdown()
        stopped.stop()
        with self.assertNoLogs("app.scheduler", level="WARNING"):
            self.assertFalse(
                run_command(
                    [sys.executable, "-c", "import time; time.sleep(60)"],
                    1,
                    stopped,
                ),
            )

    def test_failure_waits_before_retry(self) -> None:
        """Source failures do not create a tight retry loop."""
        stopped = Shutdown()
        with (
            patch("app.scheduler.run_command", side_effect=[False, True]) as command,
            patch.object(stopped, "wait") as wait,
        ):
            calls = 0
            clock = 0.0

            def wait_and_stop(seconds: float) -> bool:
                nonlocal calls, clock
                calls += 1
                clock += seconds
                if calls == 2:
                    stopped.stop()
                return stopped.requested

            wait.side_effect = wait_and_stop
            with patch("app.scheduler.monotonic", side_effect=lambda: clock):
                schedule({"example": ["collector"]}, 600, 10, stopped)
            self.assertEqual(command.call_count, 2)
            self.assertEqual(wait.call_count, 2)
            self.assertEqual([call.args[0] for call in wait.call_args_list], [300, 600])

    def test_failed_dataset_does_not_skip_or_refetch_successful_dataset(self) -> None:
        """One process schedules independent retries without another container."""
        stopped = Shutdown()
        clock = 0.0
        waits = []

        def advance(seconds: float) -> bool:
            nonlocal clock
            waits.append(seconds)
            clock += seconds
            if len(waits) == 2:
                stopped.stop()
            return stopped.requested

        with (
            patch("app.scheduler.monotonic", side_effect=lambda: clock),
            patch("app.scheduler.run_command", side_effect=[False, True, True]) as run,
            patch.object(stopped, "wait", side_effect=advance),
        ):
            schedule(
                {"a": ["collector", "a"], "b": ["collector", "b"]}, 600, 10, stopped
            )
        self.assertEqual(
            [call.args[0] for call in run.call_args_list],
            [
                ["collector", "a"],
                ["collector", "b"],
                ["collector", "a"],
            ],
        )
        self.assertEqual(waits, [300, 300])

    def test_shared_volume_rejects_second_scheduler(self) -> None:
        """A second container using the same volume cannot start another collector."""
        with tempfile.TemporaryDirectory() as directory:
            lock_path = Path(directory) / "collector.lock"
            with lock_path.open("a") as lock:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                result = subprocess.run(  # noqa: S603
                    [
                        str(Path(sys.executable).with_name("offstreet")),
                        "schedule",
                        "--kind",
                        "catalog",
                        "--interval",
                        "86400",
                        "--timeout",
                        "300",
                        "--lock",
                        str(lock_path),
                    ],
                    capture_output=True,
                    text=True,
                    timeout=5,
                    check=False,
                )
                self.assertEqual(result.returncode, 1)
                self.assertIn("Scheduler unavailable", result.stderr)
                self.assertEqual(result.stdout, "")

    def test_rejects_nonpositive_intervals(self) -> None:
        """Configuration cannot accidentally busy-loop or disable the deadline."""
        for interval, timeout in (("0", "300"), ("1", "-1")):
            result = CliRunner().invoke(
                app,
                [
                    "schedule",
                    "-k",
                    "catalog",
                    "--lock",
                    "unused",
                    "--interval",
                    interval,
                    "--timeout",
                    timeout,
                ],
            )
            self.assertEqual(result.exit_code, 2)
