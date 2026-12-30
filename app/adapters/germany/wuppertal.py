"""Reviewed Wuppertal garages from MOBIDROM."""

from mobidrom import ParkingFeed

from app.providers.mobidrom import (
    MobidromObservations,
    ReviewedSelection,
    ReviewedSite,
    Roster,
)

SELECTION = ReviewedSelection(
    feed=ParkingFeed.PARKING_WUPPERTAL,
    bounds=(7.13, 51.25, 7.21, 51.28),
    roster=Roster.FULL_FEED,
    source_type="carPark",
    facility_type="garage",
    expected={
        "4[PH Alter Markt]": ReviewedSite("PH Alter Markt"),
        "18[City Arkaden]": ReviewedSite("City Arkaden"),
        "27[Johannisberg]": ReviewedSite("Johannisberg"),
        "34[St. Josef]": ReviewedSite("St. Josef"),
        "35[Hofaue City]": ReviewedSite("Hofaue City"),
    },
    excluded=frozenset(
        [
            "1[Parlamentstraße]",
            "2[Zwinglistraße]",
            "3[Wegnerstraße - Onstreet]",
            "5[PH Rathaus]",
            "6[PP Markt]",
            "7[PP Wegnerstraße]",
            "8[PH Werther Carree]",
            "9[PH C&A]",
            "10[PH Lindenstraße]",
            "11[PP Bleicherstraße]",
            "12[Kleine Flurstraße]",
            "13[Paul-Humburg-Straße]",
            "14[Große Flurstraße]",
            "15[Rolingswerth]",
            "16[Höhne]",
            "17[Rudolf-Herzog-Straße]",
            "19[Am Kasinogarten]",
            "20[Lucasstraße]",
            "21[Hofkamp]",
            "22[Sparkasse]",
            "23[Fleming's Hotel]",
            "24[Karlsplatz]",
            "25[Galeria Kaufhof]",
            "26[Morianstraße]",
            "28[Rathaus-Galerie]",
            "29[Kleine Klotzbahn]",
            "30[CinemaxX]",
            "31[Ohligsmühle]",
            "32[Stadthalle]",
            "33[Stadthalle/Hotel]",
            "36[Hauptbahnhof]",
            "37[City Plaza]",
            "38[Rathaus Große Flurstraße P2]",
            "39[Rathaus Große Flurstraße P3]",
            "40[St Etienne Ufer]",
            "41[Winklerstraße]",
            "42[Haus der Jugend]",
            "43[Sparkasse]",
            "44[Turnstraße]",
            "45[Bahnhof Barmen / Oper]",
            "46[Opernhaus]",
            "47[Stresemannstraße]",
            "48[Aue (PP)]",
            "49[Aue (Staples)]",
            "50[Aue 12 (PH)]",
            "51[Aue 2]",
            "52[Auer Schulstraße]",
            "53[Bundesallee]",
            "54[Obergrünewalder Straße (Burger King)]",
            "55[Parken unterm Garten]",
            "56[Sparkasse]",
            "57[Teijin (Mäuerchen)]",
            "58[Platz am Kolk]",
            "59[SATURN-Neumarkt 1]",
            "60[Parkpaletten Stadthalle]",
            "61[St. Etienne Ufer]",
        ]
    ),
)


class Municipality(MobidromObservations):
    """Use complete Wuppertal publications only."""

    selection = SELECTION
