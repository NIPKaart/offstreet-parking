"""Reviewed Dortmund garages from MOBIDROM."""

from mobidrom import ParkingFeed

from app.providers.mobidrom import FacilitySelection, MobidromCatalog

# The feed alone cannot identify the reviewed selection. See docs/dortmund.md.
SITE_IDS = frozenset(
    [
        "parking-dortmund-101052",
        "parking-dortmund-101054",
        "parking-dortmund-101057",
        "parking-dortmund-101063",
        "parking-dortmund-101065",
        "parking-dortmund-101067",
        "parking-dortmund-101070",
        "parking-dortmund-101073",
        "parking-dortmund-101075",
        "parking-dortmund-101090",
        "parking-dortmund-101092",
        "parking-dortmund-103824",
        "parking-dortmund-107380",
    ]
)


SELECTION = FacilitySelection(
    feed=ParkingFeed.PARKING_DORTMUND,
    bounds=(7.45, 51.5, 7.48, 51.53),
    source_type="other",
    facility_type="garage",
    includes=SITE_IDS.__contains__,
)


class Municipality(MobidromCatalog):
    """Deliver the reviewed catalog without a second source or live readings."""

    selection = SELECTION
