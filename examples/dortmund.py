"""Export a local Dortmund catalog without occupancy."""

from typing import TYPE_CHECKING

from app.cities.germany.dortmund import GARAGES, Municipality
from app.datasets import Dataset, SourceDescription
from examples.garage_catalog import export_garages, run

if TYPE_CHECKING:
    from pathlib import Path

# Deliberately outside DATASETS, which schedules R2 delivery.
DATASET = Dataset(
    code="de-dortmund-garages",
    selection="reviewed-garages",
    source=Municipality,
    observations_enabled=False,
    description=SourceDescription(
        name="Parkplätze Dortmund",
        publisher="Stadt Dortmund",
        source_url=GARAGES.feed.value,
        licence="DL-DE-ZERO-2.0",
        terms_url="https://www.govdata.de/dl-de/zero-2-0",
        attribution=(
            "Stadt Dortmund, Parkplätze Dortmund (MOBIDROM), "
            "Datenlizenz Deutschland - Zero - Version 2.0 "
            "(https://www.govdata.de/dl-de/zero-2-0), "
            "durch NIPKaart ausgewählt und normalisiert."
        ),
        country="DE",
        subdivision="DE-NW",
        municipality_scheme="de-ags",
        municipality_code="05913000",
        municipality_name="Dortmund",
        bounds=GARAGES.bounds,
        expected_interval_hours=24,
    ),
)


async def export_catalog(output: Path, snapshot: Path | None = None) -> int:
    """Validate all identities before replacing the local file."""
    return await export_garages(DATASET, output, snapshot)


if __name__ == "__main__":
    run(DATASET, __doc__)
