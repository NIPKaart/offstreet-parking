"""Register deliverable datasets separately from source-specific HTTP clients."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Protocol

from app.cities.belgium import gent
from app.cities.germany import contipark_koeln, dortmund, hamburg, koeln
from app.cities.netherlands import amsterdam

if TYPE_CHECKING:
    from collections.abc import Callable

    from app.records import Collection


class Source(Protocol):
    """Produce normalized records and explicit evidence of a complete selection."""

    async def collect(self) -> Collection:
        """Retrieve a complete selection or raise without delivering partial data."""

    async def observe(self) -> Collection:
        """Retrieve dated observations for the same facility identities."""


@dataclass(frozen=True)
class SourceDescription:
    """How core recognises, attributes and approves a dataset (core ADR 0013)."""

    name: str
    publisher: str
    source_url: str
    licence: str | None
    terms_url: str
    attribution: str
    country: str
    subdivision: str
    municipality_scheme: str
    municipality_code: str
    municipality_name: str
    bounds: tuple[float, float, float, float]
    expected_interval_hours: int

    def as_dict(self) -> dict[str, object]:
        """Return the `source` block sent in every catalog delivery."""
        return {
            "name": self.name,
            "publisher": self.publisher,
            "source_url": self.source_url,
            "licence": self.licence,
            "terms_url": self.terms_url,
            "attribution": self.attribution,
            "area": {
                "country": self.country,
                "subdivision": self.subdivision,
                "municipality": {
                    "scheme": self.municipality_scheme,
                    "code": self.municipality_code,
                    "name": self.municipality_name,
                },
            },
            "bounds": list(self.bounds),
            "expected_interval_hours": self.expected_interval_hours,
        }


@dataclass(frozen=True)
class Dataset:
    """One delivery identity, selection and isolated collector state location."""

    code: str
    selection: str
    source: Callable[[], Source]
    description: SourceDescription
    observations_enabled: bool


DATASETS = {
    "gent": Dataset(
        code="be-gent-parking",
        selection="live-facilities-all",
        source=gent.Municipality,
        observations_enabled=True,
        description=SourceDescription(
            name="Gent realtime parkeervoorzieningen",
            publisher="Mobiliteitsbedrijf Gent",
            source_url="https://data.stad.gent/api/records/1.0/search/?dataset=bezetting-parkeergarages-real-time",
            licence=None,  # Named reuse licence is retained in terms/attribution.
            terms_url="https://www.vlaanderen.be/digitaal-vlaanderen/onze-diensten-en-platformen/open-data/voorwaarden-voor-het-hergebruik-van-overheidsinformatie/modellicentie-gratis-hergebruik",
            attribution=(
                "Mobiliteitsbedrijf Gent; Real time bezetting parkeergarages Gent; "
                "Modellicentie Gratis Hergebruik; door NIPKaart geselecteerd "
                "en genormaliseerd."
            ),
            country="BE",
            subdivision="BE-VOV",
            municipality_scheme="be-ins",
            municipality_code="44021",
            municipality_name="Gent",
            bounds=(3.65, 50.98, 3.80, 51.12),
            expected_interval_hours=24,
        ),
    ),
    "hamburg": Dataset(
        code="de-hamburg-pr",
        selection="pr-all",
        source=hamburg.Municipality,
        observations_enabled=True,
        description=SourceDescription(
            name="Hamburg Park + Ride Anlagen",
            publisher=(
                "Freie und Hansestadt Hamburg, Behörde für Verkehr und Mobilitätswende"
            ),
            source_url="https://api.hamburg.de/datasets/v1/p_und_r/collections/p_und_r/items",
            licence="DL-DE-BY-2.0",
            terms_url="https://suche.transparenz.hamburg.de/dataset/park-ride-anlagen-hamburg32",
            attribution=(
                "Freie und Hansestadt Hamburg, Behörde für Verkehr und "
                "Mobilitätswende (BVM); Park + Ride Anlagen Hamburg; "
                "Datenlizenz Deutschland - Namensnennung - Version 2.0; "
                "durch NIPKaart normalisiert."
            ),
            country="DE",
            subdivision="DE-HH",
            municipality_scheme="de-ags",
            municipality_code="02000000",
            municipality_name="Hamburg",
            bounds=(9.7, 53.35, 10.35, 53.8),
            expected_interval_hours=24,
        ),
    ),
    "amsterdam": Dataset(
        code="nl-amsterdam-garages",
        selection="car-garages-and-pr",
        source=amsterdam.Municipality,
        # Licence and terms verified on data.overheid.nl on 2026-09-28.
        observations_enabled=True,
        description=SourceDescription(
            name="Amsterdam parkeergarages en P+R",
            publisher="Gemeente Amsterdam",
            source_url="https://p-info.vorin-amsterdam.nl/v1/ParkingLocation.json",
            licence="CC-BY-4.0",
            terms_url="https://data.overheid.nl/dataset/9orkef6t-au29g",
            attribution=(
                "Gemeente Amsterdam; Actuele beschikbaarheid Parkeergarages; CC-BY 4.0."
            ),
            country="NL",
            subdivision="NL-NH",
            municipality_scheme="nl-cbs",
            municipality_code="GM0363",
            municipality_name="Amsterdam",
            bounds=(4.65, 52.2, 5.15, 52.5),
            expected_interval_hours=24,
        ),
    ),
    "koeln": Dataset(
        code="de-koeln-garages",
        selection="reviewed-garages",
        source=koeln.Municipality,
        observations_enabled=False,
        description=SourceDescription(
            name="Parkplätze Köln",
            publisher="Stadt Köln",
            source_url=koeln.GARAGES.feed.value,
            licence="DL-DE-ZERO-2.0",
            terms_url="https://www.govdata.de/dl-de/zero-2-0",
            attribution=(
                "Stadt Köln, Parkplätze Köln (MOBIDROM), "
                "Datenlizenz Deutschland - Zero - Version 2.0 "
                "(https://www.govdata.de/dl-de/zero-2-0), "
                "durch NIPKaart ausgewählt und normalisiert."
            ),
            country="DE",
            subdivision="DE-NW",
            municipality_scheme="de-ags",
            municipality_code="05315000",
            municipality_name="Köln",
            bounds=koeln.GARAGES.bounds,
            expected_interval_hours=24,
        ),
    ),
    "koeln-contipark": Dataset(
        code="de-koeln-contipark",
        selection="reviewed-garages",
        source=contipark_koeln.Contipark,
        observations_enabled=False,
        description=SourceDescription(
            name="Parkplätze Contipark",
            publisher=(
                "Contipark Parkgaragen GmbH und Contipark International Parking GmbH"
            ),
            source_url=contipark_koeln.GARAGES.feed.value,
            licence="DL-DE-BY-2.0",
            terms_url="https://www.govdata.de/dl-de/by-2-0",
            attribution=(
                "Contipark Parkgaragen GmbH und Contipark International Parking GmbH, "
                "Parkplätze Contipark (MOBIDROM), "
                "Datenlizenz Deutschland - Namensnennung - Version 2.0 "
                "(https://www.govdata.de/dl-de/by-2-0), "
                "durch NIPKaart ausgewählt und normalisiert."
            ),
            country="DE",
            subdivision="DE-NW",
            municipality_scheme="de-ags",
            municipality_code="05315000",
            municipality_name="Köln",
            bounds=contipark_koeln.GARAGES.bounds,
            expected_interval_hours=24,
        ),
    ),
    "dortmund": Dataset(
        code="de-dortmund-garages",
        selection="reviewed-garages",
        source=dortmund.Municipality,
        observations_enabled=False,
        description=SourceDescription(
            name="Parkplätze Dortmund",
            publisher="Stadt Dortmund",
            source_url=dortmund.GARAGES.feed.value,
            licence="DL-DE-ZERO-2.0",
            terms_url="https://www.govdata.de/dl-de/zero-2-0",
            attribution=(
                "Stadt Dortmund, Parkplätze Dortmund (MOBIDROM), "
                "Datenlizenz Deutschland - Zero - Version 2.0 "
                "(https://www.govdata.de/dl-de/zero-2-0), "
                "durch NIPKaart ausgewählt und normalisiert."
            ),
            country="DE",
            subdivision="DE-NW",
            municipality_scheme="de-ags",
            municipality_code="05913000",
            municipality_name="Dortmund",
            bounds=dortmund.GARAGES.bounds,
            expected_interval_hours=24,
        ),
    ),
}


KINDS = ("catalog", "observations")


def cities_for(kind: str) -> list[str]:
    """Every registered dataset delivers a catalog. Observations require opt-in."""
    if kind == "catalog":
        return list(DATASETS)
    if kind == "observations":
        return [
            city for city, dataset in DATASETS.items() if dataset.observations_enabled
        ]
    raise ValueError(kind)
