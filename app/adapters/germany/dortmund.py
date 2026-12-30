"""Reviewed Dortmund garages from MOBIDROM."""

from mobidrom import ParkingFeed

from app.providers.mobidrom import (
    MobidromCatalog,
    ReviewedSelection,
    ReviewedSite,
    Roster,
)

SELECTION = ReviewedSelection(
    feed=ParkingFeed.PARKING_DORTMUND,
    bounds=(7.45, 51.5, 7.48, 51.53),
    roster=Roster.FULL_FEED,
    source_type="other",
    facility_type="garage",
    expected={
        "parking-dortmund-101052": ReviewedSite(
            "Friedensplatz", point=(7.46717, 51.510227), address="Dortmund"
        ),
        "parking-dortmund-101054": ReviewedSite(
            "Rathaus / Stadtgarten",
            point=(7.463947300000025, 51.511364),
            address="Dortmund",
        ),
        "parking-dortmund-101057": ReviewedSite(
            "Hansaplatz / Karstadt", point=(7.4643874, 51.51304), address="Dortmund"
        ),
        "parking-dortmund-101063": ReviewedSite(
            "Thier - Galerie", point=(7.460323, 51.51269), address="Dortmund"
        ),
        "parking-dortmund-101065": ReviewedSite(
            "Bissenkamp", point=(7.464931, 51.515503), address="Dortmund"
        ),
        "parking-dortmund-101067": ReviewedSite(
            "Konzerthaus / Burgwall",
            point=(7.467940299999969, 51.517082),
            address="Dortmund",
        ),
        "parking-dortmund-101070": ReviewedSite(
            "Freistuhl / Bibliothek", point=(7.46234, 51.51601), address="Dortmund"
        ),
        "parking-dortmund-101073": ReviewedSite(
            "Doc", point=(7.458649, 51.515232), address="Dortmund"
        ),
        "parking-dortmund-101075": ReviewedSite(
            "Westentor", point=(7.456634, 51.515114), address="Dortmund"
        ),
        "parking-dortmund-101090": ReviewedSite(
            "Dietrich - Keuning - Haus", point=(7.462009, 51.52121), address="Dortmund"
        ),
        "parking-dortmund-101092": ReviewedSite(
            "Hauptbahnhof", point=(7.457335, 51.51672), address="Dortmund"
        ),
        "parking-dortmund-103824": ReviewedSite(
            "Kuckelke", point=(7.46911, 51.516224), address="Dortmund"
        ),
        "parking-dortmund-107380": ReviewedSite(
            "Theater", point=(7.461676599999951, 51.511166), address="Dortmund"
        ),
    },
    excluded=frozenset(
        [
            "parking-dortmund-101059",  # Kath. Centrum
            "parking-dortmund-101061",  # Kolping Str.
            "parking-dortmund-101088",  # Dortmunder U
            "parking-dortmund-101095",  # CineStar
            "parking-dortmund-101099",  # Klinikum Dortmund
            "parking-dortmund-107394",  # St.-Johannes-Hospital
            "parking-dortmund-49249524",  # Alte Post / NH Hotel
        ]
    ),
)


class Municipality(MobidromCatalog):
    """Deliver the reviewed catalog without a second source or live readings."""

    selection = SELECTION
