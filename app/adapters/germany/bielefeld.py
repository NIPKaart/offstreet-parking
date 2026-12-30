"""Reviewed Bielefeld garages from MOBIDROM."""

from mobidrom import ParkingFeed

from app.providers.mobidrom import (
    MobidromCatalog,
    ReviewedSelection,
    ReviewedSite,
    Roster,
)

SELECTION = ReviewedSelection(
    feed=ParkingFeed.PARKING_BIELEFELD,
    bounds=(8.52, 52.01, 8.55, 52.04),
    roster=Roster.FIXED_IDS,
    source_type="other",
    facility_type="garage",
    expected={
        "parking-parking-spaces-bielefeld-8529865201903": ReviewedSite(
            "Tiefgarage Altstadt-Carré",
            point=(8.529861012945673, 52.0190336297982),
            address="Waldhof, 33602 Bielefeld",
            access=("Waldhof 19",),
        ),
        "parking-parking-spaces-bielefeld-8535615202930": ReviewedSite(
            "Parkhaus Stadthalle",
            point=(8.535611335097366, 52.02930338048056),
            address="Nahariyastraße, 33602 Bielefeld",
            access=("gegenüber Nahariyastraße 1",),
        ),
        "parking-parking-spaces-bielefeld-8532295203015": ReviewedSite(
            "Parkhaus Bahnhofsviertel 1",
            point=(8.532294845083191, 52.030153307248106),
            address="Boulevard, 33613 Bielefeld",
            access=("Joseph-Massolle-Straße 1",),
        ),
        "parking-parking-spaces-bielefeld-8535715201750": ReviewedSite(
            "Parkhaus Ankergärten",
            point=(8.535716195192979, 52.01750248475373),
            address="Ravensberger Straße, 33602 Bielefeld",
            access=("zwischen Ravensberger Straße 10b und 12a",),
        ),
        "parking-parking-spaces-bielefeld-8536835202623": ReviewedSite(
            "Tiefgarage Willy-Brandt-Platz",
            point=(8.536835517806162, 52.02623436035181),
            address="Neumarkt, 33602 Bielefeld",
            access=("Kavalleriestraße 13 und Herforder Straße 22",),
        ),
        "parking-parking-spaces-bielefeld-8531145201895": ReviewedSite(
            "Tiefgarage Welle",
            point=(8.531149775103607, 52.01895559872853),
            address="Am Bach, 33602 Bielefeld",
            access=("Am Bach 20",),
        ),
        "parking-parking-spaces-bielefeld-8528655202811": ReviewedSite(
            "Parkhaus Am Hauptbahnhof",
            point=(8.528651617036083, 52.028114648464076),
            address="Jöllenbecker Straße, 33613 Bielefeld",
            access=("Große-Kurfürsten-Straße 81 und Jöllenbecker Straße 21",),
        ),
        "parking-parking-spaces-bielefeld-8533355202198": ReviewedSite(
            "Parkhaus Am Jahnplatz",
            point=(8.533350402392932, 52.021981714937496),
            address="Niederwall, 33602 Bielefeld",
            access=("gegenüber Renteistraße 6",),
        ),
        "parking-parking-spaces-bielefeld-8529185202391": ReviewedSite(
            "Parkhaus Karstadt",
            point=(8.529187514939203, 52.0239141316539),
            address="Elsa-Brändström-Straße, 33602 Bielefeld",
            access=("Elsa-Brändström-Straße 6",),
        ),
        "parking-parking-spaces-bielefeld-8534085202464": ReviewedSite(
            "Parkhaus Centrum",
            point=(8.534084237607264, 52.024642357186835),
            address="Jahnplatz, 33602 Bielefeld",
            access=("Herforder Straße 9",),
        ),
        "parking-parking-spaces-bielefeld-8527735202315": ReviewedSite(
            "Parkhaus Am Zwinger",
            point=(8.527737774028175, 52.02315533363233),
            address="Am Zwinger, 33602 Bielefeld",
            access=("Am Zwinger 14",),
        ),
        "parking-parking-spaces-bielefeld-8536135202204": ReviewedSite(
            "Tiefgarage Neues Rathaus",
            point=(8.536134838058244, 52.02204108200123),
            address="Körnerstraße, 33602 Bielefeld",
            access=("über Körnerstraße",),
        ),
        "parking-parking-spaces-bielefeld-8538245202421": ReviewedSite(
            "Tiefgarage Kesselbrink",
            point=(8.538249019071927, 52.0242103720851),
            address="Kesselbrink, 33602 Bielefeld",
            access=("Friedrich-Ebert-Straße 17 und Friedrich-Verleger Straße 16",),
        ),
        "parking-parking-spaces-bielefeld-8533465202597": ReviewedSite(
            "Parkhaus LOOM",
            point=(8.533461160758964, 52.0259740649049),
            address="Stresemannstraße, 33602 Bielefeld",
            access=("gegenüber Zimmerstraße 10",),
        ),
        "parking-parking-spaces-bielefeld-8535805202021": ReviewedSite(
            "Tiefgarage Am Theater",
            point=(8.535801236757415, 52.02021153869174),
            address="Brunnenstraße, 33602 Bielefeld",
            access=("Brunnenstraße 4",),
        ),
        "parking-parking-spaces-bielefeld-8529955202620": ReviewedSite(
            "Tiefgarage Marktpassage (nicht für gasbetriebene Fahrzeuge!)",
            point=(8.529951224338006, 52.026207097027644),
            address="Friedenstraße, 33602 Bielefeld",
            access=("Friedenstraße 20",),
        ),
    },
)


class Municipality(MobidromCatalog):
    """Keep the municipal catalog independent of undated counts."""

    selection = SELECTION
