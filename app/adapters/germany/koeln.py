"""Reviewed Köln garages from MOBIDROM."""

from mobidrom import ParkingFeed

from app.providers.mobidrom import (
    MobidromCatalog,
    ReviewedSelection,
    ReviewedSite,
    Roster,
)

SELECTION = ReviewedSelection(
    feed=ParkingFeed.PARKING_KOELN,
    bounds=(6.93, 50.93, 7.005, 50.955),
    roster=Roster.FULL_FEED,
    source_type="carPark",
    facility_type="garage",
    expected={
        "D_P001": ReviewedSite("LANXESS arena P1"),
        "D_P002": ReviewedSite("LANXESS arena P2"),
        "D_P004": ReviewedSite("LANXESS arena P4"),
        "D_P006": ReviewedSite("Köln Arcaden"),
        "PH01": ReviewedSite("Hauptbahnhof"),
        "PH02": ReviewedSite("Am Dom"),
        "PH04": ReviewedSite("Brückenstraße"),
        "PH05": ReviewedSite("REWE"),
        "PH06": ReviewedSite("Maastrichter Straße"),
        "PH07": ReviewedSite("Im Klapperhof"),
        "PH09": ReviewedSite("Philharmonie"),
        "PH10": ReviewedSite("Stadtmitte"),
        "PH13": ReviewedSite("Schildergasse"),
        "PH14": ReviewedSite("Theater"),
        "PH15": ReviewedSite("Opern Passagen"),
        "PH16": ReviewedSite("Maritim"),
        "PH17": ReviewedSite("Am Neumarkt"),
        "PH18": ReviewedSite("Am Friesenplatz (Alte Wallgasse)"),
        "PH19": ReviewedSite("Am Gürzenich"),
        "PH20": ReviewedSite("Karstadt"),
        "PH22": ReviewedSite("Heumarkt"),
        "PH23": ReviewedSite("Lungengasse"),
        "PH24": ReviewedSite("Wolfsstraße"),
        "PH25": ReviewedSite("Bazaar de Cologne"),
        "PH26": ReviewedSite("Quincy"),
        "PH29": ReviewedSite("Kaiser-Wilhelm-Ring"),
        "PH30": ReviewedSite("Rudolfplatz"),
        "PH31": ReviewedSite("An Farina"),
        "PH33": ReviewedSite("Mediapark"),
        "PH35": ReviewedSite("Ring Karree"),
        "PH38": ReviewedSite("Altstadt-Nord/Hbf"),
    },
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


class Municipality(MobidromCatalog):
    """Export identities only while the city warns about unreliable readings."""

    selection = SELECTION
