"""Reviewed Bielefeld garages from MOBIDROM."""

from mobidrom import ParkingFeed

from app.providers.mobidrom import FacilitySelection, MobidromCatalog

# The feed alone cannot identify the reviewed selection. See docs/bielefeld.md.
SITE_IDS = frozenset(
    [
        "parking-parking-spaces-bielefeld-8527735202315",
        "parking-parking-spaces-bielefeld-8528655202811",
        "parking-parking-spaces-bielefeld-8529185202391",
        "parking-parking-spaces-bielefeld-8529865201903",
        "parking-parking-spaces-bielefeld-8529955202620",
        "parking-parking-spaces-bielefeld-8531145201895",
        "parking-parking-spaces-bielefeld-8532295203015",
        "parking-parking-spaces-bielefeld-8533355202198",
        "parking-parking-spaces-bielefeld-8533465202597",
        "parking-parking-spaces-bielefeld-8534085202464",
        "parking-parking-spaces-bielefeld-8535615202930",
        "parking-parking-spaces-bielefeld-8535715201750",
        "parking-parking-spaces-bielefeld-8535805202021",
        "parking-parking-spaces-bielefeld-8536135202204",
        "parking-parking-spaces-bielefeld-8536835202623",
        "parking-parking-spaces-bielefeld-8538245202421",
    ]
)


SELECTION = FacilitySelection(
    feed=ParkingFeed.PARKING_BIELEFELD,
    bounds=(8.52, 52.01, 8.55, 52.04),
    source_type="other",
    facility_type="garage",
    includes=SITE_IDS.__contains__,
)


class Municipality(MobidromCatalog):
    """Keep the municipal catalog independent of undated counts."""

    selection = SELECTION
