"""Export a local Wuppertal catalog and observations from a single response."""

from typing import TYPE_CHECKING

from app.cities.germany.wuppertal import GARAGES, Municipality
from app.datasets import Dataset, SourceDescription
from examples.garage_pair import export_garages, run

if TYPE_CHECKING:
    from pathlib import Path

# Deliberately outside DATASETS, which schedules R2 delivery.
DATASET = Dataset(
    code="de-wuppertal-garages",
    selection="reviewed-garages",
    source=Municipality,
    observations_enabled=True,
    description=SourceDescription(
        name="Parkplätze Wuppertal",
        publisher="Stadt Wuppertal",
        source_url=GARAGES.feed.value,
        licence="DL-DE-ZERO-2.0",
        terms_url="https://www.govdata.de/dl-de/zero-2-0",
        attribution=(
            "Stadt Wuppertal, Parkplätze Wuppertal (MOBIDROM), "
            "Datenlizenz Deutschland - Zero - Version 2.0 "
            "(https://www.govdata.de/dl-de/zero-2-0), "
            "durch NIPKaart ausgewählt und normalisiert."
        ),
        country="DE",
        subdivision="DE-NW",
        municipality_scheme="de-ags",
        municipality_code="05124000",
        municipality_name="Wuppertal",
        bounds=GARAGES.bounds,
        expected_interval_hours=24,
    ),
)


async def export_pair(directory: Path, snapshot: Path | None = None) -> int:
    """Export the municipal garage selection."""
    return await export_garages(DATASET, directory, snapshot)


def main() -> None:
    """Keep Wuppertal out of the scheduler and the R2 collector."""
    run(DATASET, __doc__)


if __name__ == "__main__":
    main()
