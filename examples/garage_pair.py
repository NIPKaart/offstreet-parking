"""Export both v3 streams locally from one reviewed NRW snapshot."""

import argparse
import asyncio
from datetime import UTC, datetime
from pathlib import Path
from typing import TYPE_CHECKING

from app.export import FETCH_TIMEOUT, write_payload, write_records
from app.observations import observation_payload
from app.providers.mobidrom import MobidromObservations
from app.records import Collection
from examples.nrw import read_snapshot

if TYPE_CHECKING:
    from app.datasets import Dataset


async def export_garages(
    dataset: Dataset, directory: Path, snapshot: Path | None
) -> int:
    """Check both streams before writing, preserving the original retrieval time."""
    fetched = datetime.now(UTC)
    source = dataset.source()
    if not isinstance(source, MobidromObservations):
        raise TypeError(dataset.code)
    if snapshot is not None:
        fetched = datetime.strptime(snapshot.stem, "%Y%m%dT%H%M%SZ").replace(tzinfo=UTC)
        source.snapshot = read_snapshot(snapshot, source.selection.feed, fetched)
    async with asyncio.timeout(FETCH_TIMEOUT):
        result = await source.observe()
    payload = observation_payload(dataset, result, fetched)
    catalog = Collection(
        payload["identity_records"],
        result.total_count,
        result.pages_fetched,
        result.complete,
    )
    await asyncio.to_thread(directory.mkdir, parents=True, exist_ok=True)
    count = write_records(dataset, catalog, directory / "catalog.json", fetched)
    write_payload(payload, directory / "observations.json")
    return count


def run(dataset: Dataset, description: str | None) -> None:
    """Write a local pair without scheduling or uploading it."""
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("--snapshot", type=Path)
    parser.add_argument("--directory", type=Path, required=True)
    args = parser.parse_args()
    count = asyncio.run(export_garages(dataset, args.directory, args.snapshot))
    print(f"Exported {count} garages and observations to {args.directory}")
