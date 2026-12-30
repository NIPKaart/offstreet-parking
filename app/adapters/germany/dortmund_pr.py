"""Dortmund park and ride facilities."""

from mobidrom import ParkingFeed

from app.adapters.germany.dortmund import DortmundSelection
from app.providers.mobidrom import MobidromCatalog

REVIEW = {
    "park-and-ride-dortmund-553258": ("P&R Westfalenpark", 7.465905, 51.49663),
    "park-and-ride-dortmund-553319": ("P&R Hafen", 7.443771399999989, 51.52291),
    "park-and-ride-dortmund-553203": (
        "P&R Schulte-Rödding",
        7.489934399999955,
        51.549355,
    ),
    "park-and-ride-dortmund-553286": ("P&R Hauptfriedhof", 7.533066, 51.507725),
}


SITES = DortmundSelection(
    review=REVIEW,
    feed=ParkingFeed.PR_DORTMUND,
    bounds=(7.43, 51.48, 7.55, 51.56),
    expected={key: row[0] for key, row in REVIEW.items()},
    require_full_roster=True,
    source_type="other",
)


class ParkAndRide(MobidromCatalog):
    """Keep the P+R catalog separate from the garage selection."""

    garages = SITES
    facility_type = "park_and_ride"
