"""Public garages in Münster's municipal parking guidance system."""

from __future__ import annotations

import fcntl
import os
from contextlib import contextmanager
from pathlib import Path
from time import time
from typing import TYPE_CHECKING

from muenster import Garage, ODPMuensterError, StadtMuenster

from app.records import Collection, SourceError, timestamp

if TYPE_CHECKING:
    from collections.abc import Iterator


@contextmanager
def request_slot() -> Iterator[None]:
    """Share the city's one-request-per-minute limit across both streams."""
    directory = (
        Path(os.getenv("XDG_STATE_HOME") or Path.home() / ".local/state") / "offstreet"
    )
    directory.mkdir(parents=True, exist_ok=True)
    last = directory / "muenster.last"
    with (directory / "muenster.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if last.exists() and time() - last.stat().st_mtime < 60:
            msg = "Münster allows one request per minute"
            raise SourceError(msg)
        last.touch()  # Reserve before I/O in case the process is killed.
        try:
            yield
        finally:
            last.touch()


class Municipality:
    """Keep the same municipal identities in both streams."""

    async def collect(self) -> Collection:
        """Deliver the garage catalog independently of occupancy."""
        rows = await garages()
        records = [
            {
                "external_id": row.garage_id,
                "name": row.name,
                "source_name": row.name,
                "facility_type": "garage",
                "geometry": {
                    "type": "Point",
                    "coordinates": [round(row.longitude, 7), round(row.latitude, 7)],
                },
            }
            for row in rows
        ]
        return Collection(records, len(records), 1, complete=True)

    async def observe(self) -> Collection:
        """Use the source refresh time, never the download time."""
        rows = await garages()
        return Collection(
            [observation(row) for row in rows], len(rows), 1, complete=True
        )


async def garages() -> list[Garage]:
    """Exclude surface lots and the mixed Hafenmarkt record from the full layer."""
    try:
        with request_slot():
            async with StadtMuenster() as client:
                rows = await client.garages()
    except (ODPMuensterError, ValueError, TimeoutError) as error:
        msg = "Münster parking layer retrieval failed"
        raise SourceError(msg) from error
    selected = [
        row
        for row in rows
        if row.parking_type == "Parkhaus" and row.ref_name != "PP Hafenmarkt"
    ]
    if not selected:
        msg = "Empty Münster garage selection"
        raise SourceError(msg)
    return sorted(selected, key=lambda row: row.garage_id)


def observation(row: Garage) -> dict:
    """Hide misleading counts when the source reports a closure."""
    state = (row.status or "").casefold()
    total = row.total_capacity or None
    free = row.free_space
    status = {"geschlossen": "closed", "besetzt": "full"}.get(state)
    if state == "frei" and total and free is not None and 0 < free <= total:
        status = "counting"
    return {
        "external_id": row.garage_id,
        "observed_at": timestamp(row.updated_at),
        "source_state": "ok" if status and row.updated_at else "error",
        "status": status,
        "capacity": total,
        "available": free if status == "counting" else None,
    }
