"""Reviewed Düsseldorf garages from MOBIDROM."""

import re

from mobidrom import ParkingFeed

from app.providers.mobidrom import FacilitySelection, MobidromObservations

# Hold by PH number so a change in the descriptive ID suffix cannot bypass review.
HELD = {2, 7, 8, 24, 26, 33, 35, 37, 43, 44, 45, 47}


def is_garage(identity: str) -> bool:
    """Keep PH garages separate from district totals, P+R and other products."""
    if identity == "103[Heerdt]":
        return True
    match = re.fullmatch(r"[0-9]+\[PH ([0-9]+) - .+\]", identity)
    return match is not None and int(match[1]) not in HELD


SELECTION = FacilitySelection(
    feed=ParkingFeed.PARKING_DUESSELDORF,
    bounds=(6.715, 51.205, 6.805, 51.245),
    source_type="carPark",
    facility_type="garage",
    includes=is_garage,
)


class Municipality(MobidromObservations):
    """Use only Düsseldorf's reviewed municipal garages."""

    selection = SELECTION
