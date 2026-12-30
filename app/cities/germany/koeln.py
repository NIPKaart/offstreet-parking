"""Local Köln garage pilot. See docs/koeln.md."""

from mobidrom import ParkingFeed

from app.cities.germany.nrw import GarageSource, ReviewedGarages
from app.records import Collection, SourceError

GARAGES = ReviewedGarages(
    feed=ParkingFeed.PARKING_KOELN,
    bounds=(6.93, 50.93, 7.005, 50.955),
    expected={
        "D_P001": "LANXESS arena P1",
        "D_P002": "LANXESS arena P2",
        "D_P004": "LANXESS arena P4",
        "D_P006": "Köln Arcaden",
        "PH01": "Hauptbahnhof",
        "PH02": "Am Dom",
        "PH04": "Brückenstraße",
        "PH05": "REWE",
        "PH06": "Maastrichter Straße",
        "PH07": "Im Klapperhof",
        "PH09": "Philharmonie",
        "PH10": "Stadtmitte",
        "PH13": "Schildergasse",
        "PH14": "Theater",
        "PH15": "Opern Passagen",
        "PH16": "Maritim",
        "PH17": "Am Neumarkt",
        "PH18": "Am Friesenplatz (Alte Wallgasse)",
        "PH19": "Am Gürzenich",
        "PH20": "Karstadt",
        "PH22": "Heumarkt",
        "PH23": "Lungengasse",
        "PH24": "Wolfsstraße",
        "PH25": "Bazaar de Cologne",
        "PH26": "Quincy",
        "PH29": "Kaiser-Wilhelm-Ring",
        "PH30": "Rudolfplatz",
        "PH31": "An Farina",
        "PH33": "Mediapark",
        "PH35": "Ring Karree",
        "PH38": "Altstadt-Nord/Hbf",
    },
    require_full_roster=True,
    excluded=frozenset(
        [
            "D_P003",
            "PH03",
            "PH11",
            "W_P001",
            "W_P003",
            "W_P004",
            "W_P006",
            "W_P007",
            "W_P08o",
            "W_P08w",
        ]
    ),
)


class Municipality(GarageSource):
    """Export identities only while the city warns about unreliable readings."""

    garages = GARAGES

    async def observe(self) -> Collection:
        """Block observation delivery even for recent source timestamps."""
        msg = "Köln occupancy suspended during municipal maintenance"
        raise SourceError(msg)
