"""Export a local Köln catalog without occupancy."""

import argparse
import asyncio
from datetime import UTC, datetime
from pathlib import Path

from app.cities.germany.koeln import GARAGES, Municipality
from app.datasets import Dataset, SourceDescription
from app.export import FETCH_TIMEOUT, write_records
from examples.nrw import read_snapshot

# Deliberately outside DATASETS, which schedules R2 delivery.
DATASET = Dataset(
    code="de-koeln-garages",
    selection="reviewed-garages",
    source=Municipality,
    description=SourceDescription(
        name="Parkplätze Köln",
        publisher="Stadt Köln",
        source_url=GARAGES.feed.value,
        licence="DL-DE-ZERO-2.0",
        terms_url="https://www.govdata.de/dl-de/zero-2-0",
        attribution=(
            "Stadt Köln, Parkplätze Köln (MOBIDROM), "
            "Datenlizenz Deutschland - Zero - Version 2.0 "
            "(https://www.govdata.de/dl-de/zero-2-0), "
            "durch NIPKaart ausgewählt und normalisiert."
        ),
        country="DE",
        subdivision="DE-NW",
        municipality_scheme="de-ags",
        municipality_code="05315000",
        municipality_name="Köln",
        bounds=GARAGES.bounds,
        expected_interval_hours=24,
    ),
)


async def export_catalog(output: Path, snapshot: Path | None = None) -> int:
    """Validate all identities before replacing the local file."""
    fetched = datetime.now(UTC)
    source = Municipality()
    if snapshot is not None:
        fetched = datetime.strptime(snapshot.stem, "%Y%m%dT%H%M%SZ").replace(tzinfo=UTC)
        source.snapshot = read_snapshot(snapshot, GARAGES.feed, fetched)
    async with asyncio.timeout(FETCH_TIMEOUT):
        result = await source.collect()
    return write_records(DATASET, result, output, fetched)


def main() -> None:
    """Write a single local v3 catalog."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    count = asyncio.run(export_catalog(args.output, args.snapshot))
    print(f"Exported {count} garages to {args.output}")


if __name__ == "__main__":
    main()
