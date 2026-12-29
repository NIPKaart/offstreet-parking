"""Export a local Düsseldorf catalog and observations from a single response."""

import argparse
import asyncio
from datetime import UTC, datetime
from pathlib import Path

from app.cities.germany.duesseldorf import GARAGES, Municipality
from app.datasets import Dataset, SourceDescription
from app.export import FETCH_TIMEOUT, write_payload, write_records
from app.observations import observation_payload
from app.records import Collection
from examples.nrw import read_snapshot

# Deliberately outside DATASETS, which schedules R2 delivery.
DATASET = Dataset(
    code="de-duesseldorf-garages",
    selection="reviewed-garages",
    source=Municipality,
    description=SourceDescription(
        name="Parkplätze Düsseldorf",
        publisher="Landeshauptstadt Düsseldorf",
        source_url=GARAGES.feed.value,
        licence="DL-DE-BY-2.0",
        terms_url="https://www.govdata.de/dl-de/by-2-0",
        attribution=(
            "Landeshauptstadt Düsseldorf, Parkplätze Düsseldorf (MOBIDROM), "
            "Datenlizenz Deutschland - Namensnennung - Version 2.0 "
            "(https://www.govdata.de/dl-de/by-2-0), "
            "durch NIPKaart ausgewählt und normalisiert."
        ),
        country="DE",
        subdivision="DE-NW",
        municipality_scheme="de-ags",
        municipality_code="05111000",
        municipality_name="Düsseldorf",
        bounds=GARAGES.bounds,
        expected_interval_hours=24,
    ),
)


async def export_pair(directory: Path, snapshot: Path | None = None) -> int:
    """Check both streams before writing, preserving the original retrieval time."""
    fetched = datetime.now(UTC)
    source = DATASET.source()
    if snapshot is not None:
        fetched = datetime.strptime(snapshot.stem, "%Y%m%dT%H%M%SZ").replace(tzinfo=UTC)
        source = Municipality(read_snapshot(snapshot, GARAGES.feed, fetched))
    async with asyncio.timeout(FETCH_TIMEOUT):
        result = await source.observe()
    payload = observation_payload(DATASET, result, fetched)
    catalog = Collection(
        payload["identity_records"],
        result.total_count,
        result.pages_fetched,
        result.complete,
    )
    await asyncio.to_thread(directory.mkdir, parents=True, exist_ok=True)
    count = write_records(DATASET, catalog, directory / "catalog.json", fetched)
    write_payload(payload, directory / "observations.json")
    return count


def main() -> None:
    """Keep Düsseldorf out of the scheduler and the R2 collector."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", type=Path)
    parser.add_argument("--directory", type=Path, required=True)
    args = parser.parse_args()
    count = asyncio.run(export_pair(args.directory, args.snapshot))
    print(f"Exported {count} garages and observations to {args.directory}")


if __name__ == "__main__":
    main()
