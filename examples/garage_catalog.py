"""Export a reviewed local garage catalog without occupancy."""

import argparse
import asyncio
from datetime import UTC, datetime
from pathlib import Path
from typing import TYPE_CHECKING

from app.export import FETCH_TIMEOUT, write_records
from app.providers.mobidrom import MobidromCatalog
from examples.nrw import read_snapshot

if TYPE_CHECKING:
    from app.datasets import Dataset


async def export_garages(
    dataset: Dataset, output: Path, snapshot: Path | None = None
) -> int:
    """Validate all identities before replacing the local file."""
    fetched = datetime.now(UTC)
    source = dataset.source()
    if not isinstance(source, MobidromCatalog):
        raise TypeError(dataset.code)
    if snapshot is not None:
        fetched = datetime.strptime(snapshot.stem, "%Y%m%dT%H%M%SZ").replace(tzinfo=UTC)
        source.snapshot = read_snapshot(snapshot, source.selection.feed, fetched)
    async with asyncio.timeout(FETCH_TIMEOUT):
        result = await source.collect()
    return write_records(dataset, result, output, fetched)


def run(dataset: Dataset, description: str | None) -> None:
    """Write a single local v3 catalog."""
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("--snapshot", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    count = asyncio.run(export_garages(dataset, args.output, args.snapshot))
    print(f"Exported {count} facilities to {args.output}")
