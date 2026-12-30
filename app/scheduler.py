"""Run a finite collector command serially, with interruptible waits and a deadline."""

from __future__ import annotations

import fcntl
import logging
import signal
import subprocess
import sys
from pathlib import Path
from time import monotonic, sleep
from typing import TYPE_CHECKING

from app.datasets import DATASETS

if TYPE_CHECKING:
    from types import FrameType

LOGGER = logging.getLogger(__name__)


class Shutdown:
    """Keep the signal handler lock-free even as a scheduler enters a wait."""

    requested = False

    def stop(self, _signum: int = 0, _frame: FrameType | None = None) -> None:
        """Record shutdown without acquiring a lock in a signal handler."""
        self.requested = True

    def wait(self, seconds: float | None = None) -> None:
        """Check the flag at least once per second, including on idle streams."""
        deadline = float("inf") if seconds is None else monotonic() + seconds
        while not self.requested:
            remaining = deadline - monotonic()
            if remaining <= 0:
                return
            sleep(min(remaining, 1.0))


def run_command(command: list[str], timeout: int, stopped: Shutdown) -> bool:
    """Bound a child process and stop it before exiting the container."""
    if stopped.requested:
        return False
    with subprocess.Popen(command) as process:  # noqa: S603
        try:
            remaining = timeout
            while remaining > 0 and not stopped.requested:
                try:
                    return process.wait(timeout=1) == 0
                except subprocess.TimeoutExpired:
                    remaining -= 1
            if not stopped.requested:
                LOGGER.warning("Collector exceeded its deadline")
            return False
        finally:
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()


def scheduled_commands(kind: str) -> dict[str, list[str]]:
    """Run the installed CLI once per enabled dataset in registry order."""
    executable = str(Path(sys.executable).with_name("offstreet"))
    return {
        code: [executable, "collect", code, "--kind", kind]
        for code, dataset in DATASETS.items()
        if dataset.enabled_for(kind)
    }


def schedule(
    commands: dict[str, list[str]], interval: int, timeout: int, stopped: Shutdown
) -> None:
    """Run sources serially, retaining an independent retry deadline per dataset."""
    if not commands:
        LOGGER.info("No datasets enabled for this stream, waiting for shutdown")
        stopped.wait()
        return
    next_runs = dict.fromkeys(commands, 0.0)
    while not stopped.requested:
        for code, command in commands.items():
            if next_runs[code] > monotonic():
                continue
            successful = run_command(command, timeout, stopped)
            if stopped.requested:
                return
            if not successful:
                LOGGER.error("Collector failed for %s; other datasets continue", code)
            next_runs[code] = monotonic() + (
                interval if successful else min(interval, 300)
            )
        stopped.wait(max(0, min(next_runs.values()) - monotonic()))


def run_scheduler(kind: str, interval: int, timeout: int, lock_path: Path) -> None:
    """Hold a shared-volume lock and interrupt waits on shutdown."""
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s"
    )
    stopped = Shutdown()

    signal.signal(signal.SIGTERM, stopped.stop)
    signal.signal(signal.SIGINT, stopped.stop)
    with lock_path.open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        schedule(scheduled_commands(kind), interval, timeout, stopped)
