"""Reviewed Dortmund P+R facilities from MOBIDROM."""

from mobidrom import ParkingFeed

from app.providers.mobidrom import (
    MobidromCatalog,
    ReviewedSelection,
    ReviewedSite,
    Roster,
)

SELECTION = ReviewedSelection(
    feed=ParkingFeed.PR_DORTMUND,
    bounds=(7.43, 51.48, 7.55, 51.56),
    roster=Roster.FULL_FEED,
    source_type="other",
    facility_type="park_and_ride",
    expected={
        "park-and-ride-dortmund-553258": ReviewedSite(
            "P&R Westfalenpark", point=(7.465905, 51.49663), address="Dortmund"
        ),
        "park-and-ride-dortmund-553319": ReviewedSite(
            "P&R Hafen", point=(7.443771399999989, 51.52291), address="Dortmund"
        ),
        "park-and-ride-dortmund-553203": ReviewedSite(
            "P&R Schulte-Rödding",
            point=(7.489934399999955, 51.549355),
            address="Dortmund",
        ),
        "park-and-ride-dortmund-553286": ReviewedSite(
            "P&R Hauptfriedhof", point=(7.533066, 51.507725), address="Dortmund"
        ),
    },
)


class ParkAndRide(MobidromCatalog):
    """Keep the P+R catalog separate from the garage selection."""

    selection = SELECTION
