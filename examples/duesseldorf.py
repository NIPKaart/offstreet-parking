"""Export a local Düsseldorf catalog and observations from a single response."""

from typing import TYPE_CHECKING

from app.cities.germany.duesseldorf import GARAGES, Municipality
from app.datasets import Dataset, SourceDescription
from examples.garage_pair import export_garages, run

if TYPE_CHECKING:
    from pathlib import Path

# Deliberately outside DATASETS, which schedules R2 delivery.
DATASET = Dataset(
    code="de-duesseldorf-garages",
    selection="reviewed-garages",
    source=Municipality,
    observations_enabled=True,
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
    """Export the municipal garage selection."""
    return await export_garages(DATASET, directory, snapshot)


def main() -> None:
    """Keep Düsseldorf out of the scheduler and the R2 collector."""
    run(DATASET, __doc__)


if __name__ == "__main__":
    main()
