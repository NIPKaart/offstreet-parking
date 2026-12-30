"""Reviewed Herne garages from the municipal MOBIDROM feed."""

from mobidrom import ParkingFeed

from app.providers.mobidrom import FacilitySelection, MobidromCatalog

# carPark also covers surface lots. See docs/nrw-remaining.md#herne.
SITE_IDS = frozenset(
    [
        "parking-herne-parkmoeglichkeit.1",
        "parking-herne-parkmoeglichkeit.2",
        "parking-herne-parkmoeglichkeit.3",
        "parking-herne-parkmoeglichkeit.4",
    ]
)


SELECTION = FacilitySelection(
    feed=ParkingFeed.PARKING_HERNE,
    bounds=(7.15, 51.53, 7.23, 51.55),
    source_type="carPark",
    facility_type="garage",
    includes=SITE_IDS.__contains__,
)


class Municipality(MobidromCatalog):
    """Keep the municipal catalog independent of occupancy."""

    selection = SELECTION
