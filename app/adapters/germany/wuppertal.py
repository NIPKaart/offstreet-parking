"""Reviewed Wuppertal garages from MOBIDROM."""

from mobidrom import ParkingFeed

from app.providers.mobidrom import FacilitySelection, MobidromObservations

# The feed alone cannot identify the reviewed selection. See docs/wuppertal.md.
SITE_IDS = frozenset(
    [
        "18[City Arkaden]",
        "27[Johannisberg]",
        "34[St. Josef]",
        "35[Hofaue City]",
        "4[PH Alter Markt]",
    ]
)


SELECTION = FacilitySelection(
    feed=ParkingFeed.PARKING_WUPPERTAL,
    bounds=(7.13, 51.25, 7.21, 51.28),
    source_type="carPark",
    facility_type="garage",
    includes=SITE_IDS.__contains__,
)


class Municipality(MobidromObservations):
    """Use complete Wuppertal publications only."""

    selection = SELECTION
