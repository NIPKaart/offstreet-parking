"""Export the reviewed Bielefeld garages locally without occupancy."""

from typing import TYPE_CHECKING

from mobidrom import ParkingFeed, ParkingPublication, ParkingSite

from app.cities.germany.nrw import GarageSource, ReviewedGarages
from app.datasets import Dataset, SourceDescription
from app.records import Collection, SourceError
from examples.garage_catalog import export_garages, run

if TYPE_CHECKING:
    from pathlib import Path

# Fixed municipal selection from docs/nrw-remaining.md. Access text and
# display coordinates identify a facility but are not routing instructions.
REVIEW = {
    "parking-parking-spaces-bielefeld-8529865201903": (
        "Tiefgarage Altstadt-Carré",
        "Waldhof, 33602 Bielefeld",
        ("Waldhof 19",),
        8.529861012945673,
        52.0190336297982,
    ),
    "parking-parking-spaces-bielefeld-8535615202930": (
        "Parkhaus Stadthalle",
        "Nahariyastraße, 33602 Bielefeld",
        ("gegenüber Nahariyastraße 1",),
        8.535611335097366,
        52.02930338048056,
    ),
    "parking-parking-spaces-bielefeld-8532295203015": (
        "Parkhaus Bahnhofsviertel 1",
        "Boulevard, 33613 Bielefeld",
        ("Joseph-Massolle-Straße 1",),
        8.532294845083191,
        52.030153307248106,
    ),
    "parking-parking-spaces-bielefeld-8535715201750": (
        "Parkhaus Ankergärten",
        "Ravensberger Straße, 33602 Bielefeld",
        ("zwischen Ravensberger Straße 10b und 12a",),
        8.535716195192979,
        52.01750248475373,
    ),
    "parking-parking-spaces-bielefeld-8536835202623": (
        "Tiefgarage Willy-Brandt-Platz",
        "Neumarkt, 33602 Bielefeld",
        ("Kavalleriestraße 13 und Herforder Straße 22",),
        8.536835517806162,
        52.02623436035181,
    ),
    "parking-parking-spaces-bielefeld-8531145201895": (
        "Tiefgarage Welle",
        "Am Bach, 33602 Bielefeld",
        ("Am Bach 20",),
        8.531149775103607,
        52.01895559872853,
    ),
    "parking-parking-spaces-bielefeld-8528655202811": (
        "Parkhaus Am Hauptbahnhof",
        "Jöllenbecker Straße, 33613 Bielefeld",
        ("Große-Kurfürsten-Straße 81 und Jöllenbecker Straße 21",),
        8.528651617036083,
        52.028114648464076,
    ),
    "parking-parking-spaces-bielefeld-8533355202198": (
        "Parkhaus Am Jahnplatz",
        "Niederwall, 33602 Bielefeld",
        ("gegenüber Renteistraße 6",),
        8.533350402392932,
        52.021981714937496,
    ),
    "parking-parking-spaces-bielefeld-8529185202391": (
        "Parkhaus Karstadt",
        "Elsa-Brändström-Straße, 33602 Bielefeld",
        ("Elsa-Brändström-Straße 6",),
        8.529187514939203,
        52.0239141316539,
    ),
    "parking-parking-spaces-bielefeld-8534085202464": (
        "Parkhaus Centrum",
        "Jahnplatz, 33602 Bielefeld",
        ("Herforder Straße 9",),
        8.534084237607264,
        52.024642357186835,
    ),
    "parking-parking-spaces-bielefeld-8527735202315": (
        "Parkhaus Am Zwinger",
        "Am Zwinger, 33602 Bielefeld",
        ("Am Zwinger 14",),
        8.527737774028175,
        52.02315533363233,
    ),
    "parking-parking-spaces-bielefeld-8536135202204": (
        "Tiefgarage Neues Rathaus",
        "Körnerstraße, 33602 Bielefeld",
        ("über Körnerstraße",),
        8.536134838058244,
        52.02204108200123,
    ),
    "parking-parking-spaces-bielefeld-8538245202421": (
        "Tiefgarage Kesselbrink",
        "Kesselbrink, 33602 Bielefeld",
        ("Friedrich-Ebert-Straße 17 und Friedrich-Verleger Straße 16",),
        8.538249019071927,
        52.0242103720851,
    ),
    "parking-parking-spaces-bielefeld-8533465202597": (
        "Parkhaus LOOM",
        "Stresemannstraße, 33602 Bielefeld",
        ("gegenüber Zimmerstraße 10",),
        8.533461160758964,
        52.0259740649049,
    ),
    "parking-parking-spaces-bielefeld-8535805202021": (
        "Tiefgarage Am Theater",
        "Brunnenstraße, 33602 Bielefeld",
        ("Brunnenstraße 4",),
        8.535801236757415,
        52.02021153869174,
    ),
    "parking-parking-spaces-bielefeld-8529955202620": (
        "Tiefgarage Marktpassage (nicht für gasbetriebene Fahrzeuge!)",
        "Friedenstraße, 33602 Bielefeld",
        ("Friedenstraße 20",),
        8.529951224338006,
        52.026207097027644,
    ),
}


class BielefeldGarages(ReviewedGarages):
    """Check municipal identity before classifying generic parking records."""

    def select(self, publication: ParkingPublication) -> tuple[ParkingSite, ...]:
        """Require the reviewed address and point even when the name is unchanged."""
        selected = super().select(publication)
        for site in selected:
            location = (
                site.location_descriptor,
                site.specific_access_information,
                site.longitude,
                site.latitude,
            )
            if location != REVIEW[site.id][1:]:
                msg = f"Review changed Bielefeld location {site.id}"
                raise SourceError(msg)
        return selected


SITES = BielefeldGarages(
    feed=ParkingFeed.PARKING_BIELEFELD,
    bounds=(8.52, 52.01, 8.55, 52.04),
    expected={key: row[0] for key, row in REVIEW.items()},
    source_type="other",
    allow_unlisted=True,
)


class Municipality(GarageSource):
    """Keep the municipal catalog independent of undated counts."""

    garages = SITES

    async def observe(self) -> Collection:
        """Reject observation attempts before requesting the publication."""
        msg = "Bielefeld counts have no verified observation time"
        raise SourceError(msg)


DATASET = Dataset(
    code="de-bielefeld-garages",
    selection="reviewed-garages",
    source=Municipality,
    observations_enabled=False,
    description=SourceDescription(
        name="Parkplätze Bielefeld",
        publisher="Stadt Bielefeld",
        source_url=SITES.feed.value,
        licence="CC-BY-4.0",
        terms_url="https://creativecommons.org/licenses/by/4.0/",
        attribution=(
            "Stadt Bielefeld, Parkplätze Bielefeld (MOBIDROM), "
            "https://www.mobilitaetsdaten.nrw/api/ckan/en/dataset/"
            "parkplaetze-bielefeld, "
            "CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/), "
            "durch NIPKaart ausgewählt und normalisiert."
        ),
        country="DE",
        subdivision="DE-NW",
        municipality_scheme="de-ags",
        municipality_code="05711000",
        municipality_name="Bielefeld",
        bounds=SITES.bounds,
        expected_interval_hours=24,
    ),
)


async def export_catalog(output: Path, snapshot: Path | None = None) -> int:
    """Validate all identities before replacing the local file."""
    return await export_garages(DATASET, output, snapshot)


if __name__ == "__main__":
    run(DATASET, __doc__)
