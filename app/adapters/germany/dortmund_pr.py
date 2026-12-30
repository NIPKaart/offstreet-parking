"""Reviewed Dortmund P+R facilities from MOBIDROM."""

import re

from mobidrom import ParkingFeed

from app.providers.mobidrom import FacilitySelection, MobidromCatalog


def is_park_and_ride(identity: str) -> bool:
    """Use only the municipal P+R distribution and its own ID namespace."""
    return bool(re.fullmatch(r"park-and-ride-dortmund-[0-9]+", identity))


SELECTION = FacilitySelection(
    feed=ParkingFeed.PR_DORTMUND,
    bounds=(7.43, 51.48, 7.55, 51.56),
    source_type="other",
    facility_type="park_and_ride",
    includes=is_park_and_ride,
)


class ParkAndRide(MobidromCatalog):
    """Keep the P+R catalog separate from the garage selection."""

    selection = SELECTION
