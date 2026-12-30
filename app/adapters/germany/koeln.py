"""Reviewed Köln garages from MOBIDROM."""

import re

from mobidrom import ParkingFeed

from app.providers.mobidrom import FacilitySelection, MobidromCatalog


def is_garage(identity: str) -> bool:
    """Select municipal PH garages and the four verified Deutz/Kalk sites."""
    if identity in {"D_P001", "D_P002", "D_P004", "D_P006"}:
        return True
    match = re.fullmatch(r"PH([0-9]+)", identity)
    return match is not None and int(match[1]) not in {3, 11}


SELECTION = FacilitySelection(
    feed=ParkingFeed.PARKING_KOELN,
    bounds=(6.93, 50.93, 7.005, 50.955),
    source_type="carPark",
    facility_type="garage",
    includes=is_garage,
)


class Municipality(MobidromCatalog):
    """Export identities only while the city warns about unreliable readings."""

    selection = SELECTION
