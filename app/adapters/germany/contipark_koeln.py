"""Reviewed Contipark garages in Köln from MOBIDROM."""

from mobidrom import ParkingFeed, ParkingSite

from app.providers.mobidrom import FacilitySelection, MobidromCatalog
from app.records import SourceError

# The feed alone cannot identify the reviewed selection. See docs/operators.md.
SITE_IDS = frozenset(
    [
        "parking-contipark-030f3d7e-3b7b-43ef-ba67-4ee3926d3317",
        "parking-contipark-3846f4f8-fa3a-4a19-911b-20006dea3ef3",
        "parking-contipark-9dc013ba-43d7-4cdb-b19b-58ba07af2428",
        "parking-contipark-be23a81c-d32e-40c3-a8fd-673b7dbf2d17",
        "parking-contipark-e38098b5-6ed7-4c18-97c7-140b3c4607dd",
        "parking-contipark-f9c1adb1-c774-4f78-bd87-0e24c2bc9389",
    ]
)


def check_access(site: ParkingSite) -> None:
    """Require public hours and reject closure or private-only access."""
    access = site.specific_access_information
    if (
        site.temporary_closed is not False
        or not any(text.strip() for text in site.opening_times_description or ())
        or not any(text.strip() for text in access or ())
        or any(
            text.strip()
            .casefold()
            .startswith(("privat", "nur für dauerparker", "nur dauerparker"))
            for text in access or ()
        )
    ):
        msg = f"Review Contipark access for {site.id}"
        raise SourceError(msg)


SELECTION = FacilitySelection(
    feed=ParkingFeed.PARKING_CONTIPARK,
    bounds=(6.91, 50.93, 7.02, 50.97),
    source_type="carPark",
    facility_type="garage",
    includes=SITE_IDS.__contains__,
    check=check_access,
)


class Contipark(MobidromCatalog):
    """Local identity catalog with no occupancy stream."""

    selection = SELECTION
