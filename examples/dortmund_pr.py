"""Export a local Dortmund P+R catalog without occupancy."""

from typing import TYPE_CHECKING

from mobidrom import ParkingFeed

from app.cities.germany.dortmund import DortmundSelection, Municipality
from app.datasets import Dataset, SourceDescription
from examples.garage_catalog import export_garages, run

if TYPE_CHECKING:
    from pathlib import Path


REVIEW = {
    "park-and-ride-dortmund-553258": ("P&R Westfalenpark", 7.465905, 51.49663),
    "park-and-ride-dortmund-553319": ("P&R Hafen", 7.443771399999989, 51.52291),
    "park-and-ride-dortmund-553203": (
        "P&R Schulte-Rödding",
        7.489934399999955,
        51.549355,
    ),
    "park-and-ride-dortmund-553286": ("P&R Hauptfriedhof", 7.533066, 51.507725),
}


SITES = DortmundSelection(
    review=REVIEW,
    feed=ParkingFeed.PR_DORTMUND,
    bounds=(7.43, 51.48, 7.55, 51.56),
    expected={key: row[0] for key, row in REVIEW.items()},
    require_full_roster=True,
    source_type="other",
)


class ParkAndRide(Municipality):
    """Reuse Dortmund's catalog-only policy."""

    garages = SITES
    facility_type = "park_and_ride"


# Deliberately outside DATASETS, which schedules R2 delivery.
DATASET = Dataset(
    code="de-dortmund-pr",
    selection="pr-all",
    source=ParkAndRide,
    observations_enabled=False,
    description=SourceDescription(
        name="Park+Ride Dortmund",
        publisher="Stadt Dortmund",
        source_url=SITES.feed.value,
        licence="DL-DE-ZERO-2.0",
        terms_url="https://www.govdata.de/dl-de/zero-2-0",
        attribution=(
            "Stadt Dortmund, Park+Ride Dortmund (MOBIDROM), "
            "Datenlizenz Deutschland - Zero - Version 2.0 "
            "(https://www.govdata.de/dl-de/zero-2-0), "
            "durch NIPKaart ausgewählt und normalisiert."
        ),
        country="DE",
        subdivision="DE-NW",
        municipality_scheme="de-ags",
        municipality_code="05913000",
        municipality_name="Dortmund",
        bounds=SITES.bounds,
        expected_interval_hours=24,
    ),
)


async def export_catalog(output: Path, snapshot: Path | None = None) -> int:
    """Validate all identities before replacing the local file."""
    return await export_garages(DATASET, output, snapshot)


if __name__ == "__main__":
    run(DATASET, __doc__)
