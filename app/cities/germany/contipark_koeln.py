"""Review the Köln subset of Contipark before local catalog export."""

from mobidrom import ParkingFeed, ParkingPublication, ParkingSite

from app.cities.germany.nrw import GarageSource, ReviewedGarages
from app.records import Collection, SourceError


class OperatorGarages(ReviewedGarages):
    """Check all local IDs without requiring a fixed roster elsewhere in NRW."""

    def select(self, publication: ParkingPublication) -> tuple[ParkingSite, ...]:
        """Stop on local roster, location or public access changes."""
        selected = super().select(publication)
        west, south, east, north = self.bounds
        local = {
            site.id
            for site in publication.sites
            if west <= site.longitude <= east and south <= site.latitude <= north
        }
        if local != self.expected.keys() | self.excluded:
            msg = "Contipark Köln roster changed"
            raise SourceError(msg)
        for site in selected:
            if (
                site.temporary_closed is not False
                or (
                    site.location_descriptor,
                    site.longitude,
                    site.latitude,
                    site.opening_times_description,
                    site.specific_access_information,
                )
                != REVIEW[site.name]
            ):
                msg = f"Review Contipark access or location for {site.id}"
                raise SourceError(msg)
        return selected


# Source address, display point and public schedule checked in docs/operators.md.
REVIEW = {
    "Mülheim": (
        "Jan-Wellem-Straße 2, 51065",
        7.005528,
        50.960295,
        (
            "Mo 06:00 - 23:59",
            "Tu 06:00 - 23:59",
            "We 06:00 - 23:59",
            "Th 06:00 - 23:59",
            "Fr 06:00 - 23:59",
            "Sa 06:00 - 23:59",
            "So 06:00 - 23:59",
        ),
        (
            (
                "Außerhalb der Öffnungszeiten: geschlossen, keine Zugang "
                "oder Ausfahrt möglich.\n"
            ),
        ),
    ),
    "Am Zoo": (
        "Riehlerstraße 190, 50735",
        6.976415,
        50.958346,
        (
            "Mo 06:00 - 22:00",
            "Tu 06:00 - 22:00",
            "We 06:00 - 22:00",
            "Th 06:00 - 22:00",
            "Fr 06:00 - 22:00",
            "Sa 09:00 - 18:30",
            "So 09:00 - 18:30",
        ),
        (
            (
                "Außerhalb der Öffnungszeiten: geschlossen (Ausfahrt ist "
                "möglich)\nZoo-Besucher (24 Stunden) 4€"
            ),
        ),
    ),
    "Neptunplatz": (
        "Neptunstraße, 50823",
        6.918699,
        50.946589,
        (
            "Mo 07:00 - 01:00",
            "Tu 07:00 - 01:00",
            "We 07:00 - 01:00",
            "Th 07:00 - 01:00",
            "Fr 07:00 - 01:00",
            "Sa 07:00 - 01:00",
            "So 09:00 - 01:00",
        ),
        (
            (
                "Außerhalb der Öffnungszeiten: geschlossen (Ein- und "
                "Ausfahrt für Dauerparker möglich; Zugang mit Karte). Der "
                "Nachteingang befindet sich im Treppenhaus, linker Zugang "
                "oberhalb der Tiefgarage."
            ),
        ),
    ),
    "Kalk": (
        "Kalker Hauptstraße 247, 51103",
        7.008757,
        50.939153,
        (
            "Mo 06:30 - 22:00",
            "Tu 06:30 - 22:00",
            "We 06:30 - 22:00",
            "Th 06:30 - 22:00",
            "Fr 06:30 - 17:00",
            "Sa off",
            "So off",
        ),
        (
            (
                "Außerhalb der Öffnungszeiten: geschlossen (Ein- und "
                "Ausfahrt für Dauerparker möglich; Zugang mit Karte über "
                "Türöffner am Treppenhaus der Tiefgarage).\n"
            ),
        ),
    ),
    "Galerie Wiener Platz": (
        "Genovevastraße 11-15, 51065",
        7.005994,
        50.963252,
        (
            "Mo 05:00 - 20:00",
            "Tu 05:00 - 20:00",
            "We 05:00 - 20:00",
            "Th 05:00 - 20:00",
            "Fr 05:00 - 20:00",
            "Sa 05:00 - 20:00",
            "So off",
        ),
        (
            (
                "Außerhalb der Öffnungszeiten: Ein- und Ausfahrt für "
                "Dauerparker und Pcard-Kunden (Kundenkartenbesitzer) "
                "möglich. Möglichkeit der Ausfahrt für Kurzzeitparker. "
                "Lage des Nachtzugangs: Neben der Einfahrt bzw. Ausfahrt"
            ),
        ),
    ),
    "Am Willy-Millowitsch-Platz": (
        "Breite Str. 169-177, 50667",
        6.945611,
        50.938444,
        (
            "Mo 00:00 - 24:00",
            "Tu 00:00 - 24:00",
            "We 00:00 - 24:00",
            "Th 00:00 - 24:00",
            "Fr 00:00 - 24:00",
            "Sa 00:00 - 24:00",
            "So 00:00 - 24:00",
        ),
        (
            (
                "Bezahlen Sie Ihren Parkvorgang bequem online über <a "
                'href="https://arivo.info/willy-millowitsch-platz" '
                'target="_blank">https://arivo.info/willy-millowitsch-p'
                "latz</a>. Einfach den Link anklicken und Ihren "
                "Parkvorgang abschließen."
            ),
        ),
    ),
}

GARAGES = OperatorGarages(
    feed=ParkingFeed.PARKING_CONTIPARK,
    bounds=(6.91, 50.93, 7.02, 50.97),
    expected={
        "parking-contipark-3846f4f8-fa3a-4a19-911b-20006dea3ef3": "Mülheim",
        "parking-contipark-030f3d7e-3b7b-43ef-ba67-4ee3926d3317": "Am Zoo",
        "parking-contipark-e38098b5-6ed7-4c18-97c7-140b3c4607dd": "Neptunplatz",
        "parking-contipark-be23a81c-d32e-40c3-a8fd-673b7dbf2d17": "Kalk",
        "parking-contipark-9dc013ba-43d7-4cdb-b19b-58ba07af2428": (
            "Galerie Wiener Platz"
        ),
        "parking-contipark-f9c1adb1-c774-4f78-bd87-0e24c2bc9389": (
            "Am Willy-Millowitsch-Platz"
        ),
    },
    excluded=frozenset(
        [
            "parking-contipark-e2f27ab9-9057-442d-81bf-1c729bee57ed",
            "parking-contipark-020c2ef2-2e4d-42e9-b45b-093bf34d24fd",
            "parking-contipark-7aa84d96-6f7e-4706-81bf-2c09a61b6010",
            "parking-contipark-98706f24-9f79-4aba-90aa-590d9d712743",
            "parking-contipark-5e2b565d-0578-4e79-a0aa-658290f5ad67",
            "parking-contipark-52fcc95c-fe3a-4995-9728-c321cf66e482",
            "parking-contipark-ef5c3388-9cdb-4052-91c1-9ece65aee97f",
            "parking-contipark-ec86ab2a-964d-484a-a428-38e295aa5118",
            "parking-contipark-d1771c13-08e0-49d9-8f34-33d29b0cbc45",
            "parking-contipark-7073bf79-5e08-40bb-b4dc-b2be6e397fb4",
            "parking-contipark-9f8fed7f-00a0-4ed1-97a3-a103d939147f",
            "parking-contipark-85482014-119b-4760-b453-ce464e23a6ae",
            "parking-contipark-6a8f162e-2802-4de8-822f-f1311788bdf0",
            "parking-contipark-b6910feb-4fab-4063-a47c-a763d9d972b4",
            "parking-contipark-7c99d292-4476-4f05-b31e-5c9ed4b0eab9",
            "parking-contipark-c7bb85b4-3f84-4eca-810b-123485e0e320",
            "parking-contipark-f86b6e6f-64ec-4dfd-937e-b918e85a8209",
            "parking-contipark-ffb4fdb6-9c86-44c7-a592-796e274a5cfe",
        ]
    ),
)


class Contipark(GarageSource):
    """Local identity catalog with no occupancy stream."""

    garages = GARAGES

    async def observe(self) -> Collection:
        """Never convert static assignments or opening flags into readings."""
        msg = "Contipark provides no dated occupancy"
        raise SourceError(msg)
