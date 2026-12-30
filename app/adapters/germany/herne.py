"""Reviewed Herne garage from the municipal MOBIDROM feed."""

from mobidrom import ParkingFeed

from app.providers.mobidrom import FacilitySelection, MobidromCatalog

# carPark also covers surface lots. See docs/nrw-remaining.md#herne.
SELECTION = FacilitySelection(
    feed=ParkingFeed.PARKING_HERNE,
    bounds=(7.223, 51.537, 7.224, 51.538),
    source_type="carPark",
    facility_type="garage",
    includes=lambda site_id: site_id == "parking-herne-parkmoeglichkeit.1",
)


class Municipality(MobidromCatalog):
    """Keep Am Kino separate from the nearby City-Center garage."""

    selection = SELECTION
