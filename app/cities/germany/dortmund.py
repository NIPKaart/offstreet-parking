"""Validate Dortmund facilities against independent municipal classifications."""

from dataclasses import dataclass

from mobidrom import ParkingFeed, ParkingPublication, ParkingSite

from app.cities.germany.nrw import GarageSource, ReviewedGarages
from app.records import Collection, SourceError

# The feed says "other" even for garages. Bind the independent review to
# the exact source identity, name and display point in longitude-first order.
REVIEW = {
    "parking-dortmund-101052": ("Friedensplatz", 7.46717, 51.510227),
    "parking-dortmund-101054": ("Rathaus / Stadtgarten", 7.463947300000025, 51.511364),
    "parking-dortmund-101057": ("Hansaplatz / Karstadt", 7.4643874, 51.51304),
    "parking-dortmund-101063": ("Thier - Galerie", 7.460323, 51.51269),
    "parking-dortmund-101065": ("Bissenkamp", 7.464931, 51.515503),
    "parking-dortmund-101067": ("Konzerthaus / Burgwall", 7.467940299999969, 51.517082),
    "parking-dortmund-101070": ("Freistuhl / Bibliothek", 7.46234, 51.51601),
    "parking-dortmund-101073": ("Doc", 7.458649, 51.515232),
    "parking-dortmund-101075": ("Westentor", 7.456634, 51.515114),
    "parking-dortmund-101090": ("Dietrich - Keuning - Haus", 7.462009, 51.52121),
    "parking-dortmund-101092": ("Hauptbahnhof", 7.457335, 51.51672),
    "parking-dortmund-103824": ("Kuckelke", 7.46911, 51.516224),
    "parking-dortmund-107380": ("Theater", 7.461676599999951, 51.511166),
}


@dataclass(frozen=True, kw_only=True)
class DortmundSelection(ReviewedGarages):
    """Stop if the display point no longer matches the reviewed facility."""

    review: dict[str, tuple[str, float, float]]

    def select(self, publication: ParkingPublication) -> tuple[ParkingSite, ...]:
        """Validate the entire roster before interpreting the generic source type."""
        selected = super().select(publication)
        for site in selected:
            _, longitude, latitude = self.review[site.id]
            moved = (site.longitude, site.latitude) != (longitude, latitude)
            if moved or site.location_descriptor != "Dortmund":
                msg = f"Review changed Dortmund location {site.id}"
                raise SourceError(msg)
        return selected


GARAGES = DortmundSelection(
    review=REVIEW,
    feed=ParkingFeed.PARKING_DORTMUND,
    bounds=(7.45, 51.50, 7.48, 51.53),
    expected={key: row[0] for key, row in REVIEW.items()},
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
    require_full_roster=True,
    source_type="other",
)


class Municipality(GarageSource):
    """Deliver the reviewed catalog without a second source or live readings."""

    garages = GARAGES

    async def observe(self) -> Collection:
        """Block stale counts and unreliable opening flags."""
        msg = "Dortmund observations are not verified"
        raise SourceError(msg)
