"""Reviewed Düsseldorf garages from MOBIDROM."""

from mobidrom import ParkingFeed

from app.providers.mobidrom import (
    MobidromObservations,
    ReviewedSelection,
    ReviewedSite,
    Roster,
)

SELECTION = ReviewedSelection(
    feed=ParkingFeed.PARKING_DUESSELDORF,
    bounds=(6.715, 51.205, 6.805, 51.245),
    roster=Roster.AREA,
    source_type="carPark",
    facility_type="garage",
    expected={
        "103[Heerdt]": ReviewedSite("Heerdt"),
        "1[PH 01 - Ratinger Tor]": ReviewedSite("PH 01 - Ratinger Tor"),
        "3[PH 03 - Kunsthalle]": ReviewedSite("PH 03 - Kunsthalle"),
        "4[PH 04 - Carlsplatz]": ReviewedSite("PH 04 - Carlsplatz"),
        "5[PH 05 - Carsch-Haus]": ReviewedSite("PH 05 - Carsch-Haus"),
        "6[PH 06 - Kaufhof Kö]": ReviewedSite("PH 06 - Kaufhof Kö"),
        "9[PH 09 - KII / Schauspielhaus]": ReviewedSite("PH 09 - KII / Schauspielhaus"),
        "10[PH 10 - Bleichstraße]": ReviewedSite("PH 10 - Bleichstraße"),
        "11[PH 11 - Stadtmitte]": ReviewedSite("PH 11 - Stadtmitte"),
        "12[PH 12 - Kaufhof Wehrhahn]": ReviewedSite("PH 12 - Kaufhof Wehrhahn"),
        "13[PH 13 - Am Wehrhahn 72]": ReviewedSite("PH 13 - Am Wehrhahn 72"),
        "16[PH 16 - Japan-Center]": ReviewedSite("PH 16 - Japan-Center"),
        "108[PH 17 - Grupellostraße]": ReviewedSite("PH 17 - Grupellostraße"),
        "18[PH 18 - Bendemannstraße]": ReviewedSite("PH 18 - Bendemannstraße"),
        "20[PH 20 - Charlottenstr. 50]": ReviewedSite("PH 20 - Charlottenstr. 50"),
        "21[PH 21 - ParkCenter Kö]": ReviewedSite("PH 21 - ParkCenter Kö"),
        "22[PH 22 - Kreuzstraße 27]": ReviewedSite("PH 22 - Kreuzstraße 27"),
        "23[PH 23 - Crown]": ReviewedSite("PH 23 - Crown"),
        "25[PH 25 - Talstraße]": ReviewedSite("PH 25 - Talstraße"),
        "29[PH 29 - Friedrichstr.]": ReviewedSite("PH 29 - Friedrichstr."),
        "34[PH 34 - Kaiser-Park]": ReviewedSite("PH 34 - Kaiser-Park"),
        "39[PH 39 - Kö-Galerie]": ReviewedSite("PH 39 - Kö-Galerie"),
        "40[PH 40 - Kreuzstraße 62]": ReviewedSite("PH 40 - Kreuzstraße 62"),
        "42[PH 42 - Rheinufer]": ReviewedSite("PH 42 - Rheinufer"),
        "46[PH 46 - SCHADOW ARKADEN]": ReviewedSite("PH 46 - SCHADOW ARKADEN"),
        "48[PH 48 - SEVENS/Saturn]": ReviewedSite("PH 48 - SEVENS/Saturn"),
        "50[PH 50 - KÖ 59]": ReviewedSite("PH 50 - KÖ 59"),
        "51[PH 51 - GAP 15]": ReviewedSite("PH 51 - GAP 15"),
        "52[PH 52 - Düsseldorf Arcaden]": ReviewedSite("PH 52 - Düsseldorf Arcaden"),
        "53[PH 53 - Kö-Bogen/Breuninger]": ReviewedSite("PH 53 - Kö-Bogen/Breuninger"),
        "72[PH 54 - Barbarossaplatz]": ReviewedSite("PH 54 - Barbarossaplatz"),
    },
    excluded=frozenset(
        [
            "107[FLOAT]",
            "59[P+R Dominikus-Krankenhaus/ Simon-Gatzweiler-Platz]",
            "105[P+R Hamm S]",
            "2[PH 02 - Kunstsammlung]",
            "7[PH 07 - Trinkaus-Center]",
            "8[PH 08 - Hohe Straße]",
            "24[PH 24 - Moll]",
            "26[PH 26 - Luisenstraße]",
            "33[PH 33 - EDEKA/ALDI]",
            "35[PH 35 - Wehrhahn-Center]",
            "37[PH 37 - Hauptbahnhof-Ost]",
            "43[PH 43 - Liesegangstraße]",
            "44[PH 44 - Stern-Verlag]",
            "45[PH 45 - Klosterstraße]",
            "47[PH 47 - Rheinterrasse]",
            "1[PQu 01 - Altstadt]",
            "2[PQu 02 - Kö]",
            "3[PQu 03 - Schadowstraße]",
            "4[PQu 04 - Hauptbahnhof]",
            "5[PQu 05 - Friedrichstadt]",
            "6[PQu 06 - Nordstraße]",
        ]
    ),
)


class Municipality(MobidromObservations):
    """Use only Düsseldorf's reviewed municipal garages."""

    selection = SELECTION
