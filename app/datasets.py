"""Register catalogs and opt into observation delivery."""

from __future__ import annotations

from dataclasses import dataclass
from inspect import iscoroutinefunction

from app.adapters import CatalogSource, ObservationSource
from app.adapters.belgium import brussel, gent, liege
from app.adapters.germany import (
    bielefeld,
    contipark_koeln,
    dortmund,
    dortmund_pr,
    duesseldorf,
    hamburg,
    herne,
    koeln,
    wuppertal,
)
from app.adapters.netherlands import amsterdam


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
    source: type[CatalogSource]
    description: SourceDescription
    observations_enabled: bool = False

    def __post_init__(self) -> None:
        """Check adapter capabilities before starting any collection."""
        if not isinstance(self.source, type) or not iscoroutinefunction(
            getattr(self.source, "collect", None)
        ):
            msg = f"{self.code} requires an async collect method"
            raise TypeError(msg)
        if hasattr(self.source, "observe") and not iscoroutinefunction(
            self.source.observe
        ):
            msg = f"{self.code} requires an async observe method"
            raise TypeError(msg)
        if self.observations_enabled and not self.supports_observations:
            msg = f"{self.code} requires observation support"
            raise ValueError(msg)

    @property
    def supports_observations(self) -> bool:
        """Derive local capability independently of the R2 delivery settings."""
        return issubclass(self.source, ObservationSource)

    def enabled_for(self, kind: str) -> bool:
        """Apply the same delivery policy to scheduling, collection and retries."""
        if kind == "catalog":
            return True
        if kind == "observations":
            return self.observations_enabled
        raise ValueError(kind)


def register(*datasets: Dataset) -> dict[str, Dataset]:
    """Index by delivery code and reject duplicate identities at startup."""
    registry = {dataset.code: dataset for dataset in datasets}
    if len(registry) != len(datasets):
        msg = "Duplicate dataset code"
        raise ValueError(msg)
    return registry


DATASETS = register(
    Dataset(
        code="be-brussel-garages",
        selection="reviewed-garages",
        source=brussel.Municipality,
        description=SourceDescription(
            name="Openbare parkings",
            publisher="Ville de Bruxelles/Data Management",
            source_url="https://bruxellesdata.opendatasoft.com/api/records/1.0/search/?dataset=bruxelles_parkings_publics",
            licence="CC-BY-4.0",
            terms_url="https://creativecommons.org/licenses/by/4.0/",
            attribution=(
                "Ville de Bruxelles/Data Management, mobilite.brussels, "
                "Openbare parkings (https://opendata.brussels.be/explore/"
                "assets/bruxelles_parkings_publics/), "
                "CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/), "
                "selected and normalised by NIPKaart."
            ),
            country="BE",
            subdivision="BE-BRU",
            municipality_scheme="be-ins",
            municipality_code="21004",
            municipality_name="Brussel",
            bounds=(4.34, 50.83, 4.38, 50.89),
            expected_interval_hours=24,
        ),
    ),
    Dataset(
        code="be-liege-garages",
        selection="reviewed-garages",
        source=liege.Municipality,
        description=SourceDescription(
            name="Les parkings voitures hors voirie",
            publisher="Ville de Liège",
            source_url="https://opendata.liege.be/api/records/1.0/search/?dataset=parkings-voitures-hors-voirie",
            licence="CC-BY-4.0",
            terms_url="https://creativecommons.org/licenses/by/4.0/",
            attribution=(
                "Ville de Liège, Les parkings voitures hors voirie "
                "(https://opendata.liege.be/explore/dataset/"
                "parkings-voitures-hors-voirie/), "
                "CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/), "
                "selected and normalised by NIPKaart."
            ),
            country="BE",
            subdivision="BE-WLG",
            municipality_scheme="be-ins",
            municipality_code="62063",
            municipality_name="Liège",
            bounds=(5.55, 50.62, 5.59, 50.66),
            expected_interval_hours=24,
        ),
    ),
    Dataset(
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
    Dataset(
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
    Dataset(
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
    Dataset(
        code="de-koeln-garages",
        selection="reviewed-garages",
        source=koeln.Municipality,
        description=SourceDescription(
            name="Parkplätze Köln",
            publisher="Stadt Köln",
            source_url=koeln.SELECTION.feed.value,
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
            bounds=koeln.SELECTION.bounds,
            expected_interval_hours=24,
        ),
    ),
    Dataset(
        code="de-koeln-contipark",
        selection="reviewed-garages",
        source=contipark_koeln.Contipark,
        description=SourceDescription(
            name="Parkplätze Contipark",
            publisher=(
                "Contipark Parkgaragen GmbH und Contipark International Parking GmbH"
            ),
            source_url=contipark_koeln.SELECTION.feed.value,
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
            bounds=contipark_koeln.SELECTION.bounds,
            expected_interval_hours=24,
        ),
    ),
    Dataset(
        code="de-dortmund-garages",
        selection="reviewed-garages",
        source=dortmund.Municipality,
        description=SourceDescription(
            name="Parkplätze Dortmund",
            publisher="Stadt Dortmund",
            source_url=dortmund.SELECTION.feed.value,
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
            bounds=dortmund.SELECTION.bounds,
            expected_interval_hours=24,
        ),
    ),
    Dataset(
        code="de-duesseldorf-garages",
        selection="reviewed-garages",
        source=duesseldorf.Municipality,
        description=SourceDescription(
            name="Parkplätze Düsseldorf",
            publisher="Landeshauptstadt Düsseldorf",
            source_url=duesseldorf.SELECTION.feed.value,
            licence="DL-DE-BY-2.0",
            terms_url="https://www.govdata.de/dl-de/by-2-0",
            attribution=(
                "Landeshauptstadt Düsseldorf, Parkplätze Düsseldorf (MOBIDROM), "
                "Datenlizenz Deutschland - Namensnennung - Version 2.0 "
                "(https://www.govdata.de/dl-de/by-2-0), "
                "durch NIPKaart ausgewählt und normalisiert."
            ),
            country="DE",
            subdivision="DE-NW",
            municipality_scheme="de-ags",
            municipality_code="05111000",
            municipality_name="Düsseldorf",
            bounds=duesseldorf.SELECTION.bounds,
            expected_interval_hours=24,
        ),
    ),
    Dataset(
        code="de-wuppertal-garages",
        selection="reviewed-garages",
        source=wuppertal.Municipality,
        description=SourceDescription(
            name="Parkplätze Wuppertal",
            publisher="Stadt Wuppertal",
            source_url=wuppertal.SELECTION.feed.value,
            licence="DL-DE-ZERO-2.0",
            terms_url="https://www.govdata.de/dl-de/zero-2-0",
            attribution=(
                "Stadt Wuppertal, Parkplätze Wuppertal (MOBIDROM), "
                "Datenlizenz Deutschland - Zero - Version 2.0 "
                "(https://www.govdata.de/dl-de/zero-2-0), "
                "durch NIPKaart ausgewählt und normalisiert."
            ),
            country="DE",
            subdivision="DE-NW",
            municipality_scheme="de-ags",
            municipality_code="05124000",
            municipality_name="Wuppertal",
            bounds=wuppertal.SELECTION.bounds,
            expected_interval_hours=24,
        ),
    ),
    Dataset(
        code="de-dortmund-pr",
        selection="pr-all",
        source=dortmund_pr.ParkAndRide,
        description=SourceDescription(
            name="Park+Ride Dortmund",
            publisher="Stadt Dortmund",
            source_url=dortmund_pr.SELECTION.feed.value,
            licence="DL-DE-ZERO-2.0",
            terms_url="https://www.govdata.de/dl-de/zero-2-0",
            attribution=(
                "Stadt Dortmund, Park+Ride Dortmund (MOBIDROM), "
                "Datenlizenz Deutschland - Zero - Version 2.0 "
                "(https://www.govdata.de/dl-de/zero-2-0), "
                "durch NIPKaart ausgewählt und normalisiert."
            ),
            country="DE",
            subdivision="DE-NW",
            municipality_scheme="de-ags",
            municipality_code="05913000",
            municipality_name="Dortmund",
            bounds=dortmund_pr.SELECTION.bounds,
            expected_interval_hours=24,
        ),
    ),
    Dataset(
        code="de-bielefeld-garages",
        selection="reviewed-garages",
        source=bielefeld.Municipality,
        description=SourceDescription(
            name="Parkplätze Bielefeld",
            publisher="Stadt Bielefeld",
            source_url=bielefeld.SELECTION.feed.value,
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
            bounds=bielefeld.SELECTION.bounds,
            expected_interval_hours=24,
        ),
    ),
    Dataset(
        code="de-herne-garages",
        selection="reviewed-garages",
        source=herne.Municipality,
        description=SourceDescription(
            name="Parkplätze Herne",
            publisher="Stadt Herne",
            source_url=herne.SELECTION.feed.value,
            licence="DL-DE-ZERO-2.0",
            terms_url="https://www.govdata.de/dl-de/zero-2-0",
            attribution=(
                "Stadt Herne, Parkplätze Herne (MOBIDROM), "
                "Datenlizenz Deutschland - Zero - Version 2.0 "
                "(https://www.govdata.de/dl-de/zero-2-0), "
                "durch NIPKaart ausgewählt und normalisiert."
            ),
            country="DE",
            subdivision="DE-NW",
            municipality_scheme="de-ags",
            municipality_code="05916000",
            municipality_name="Herne",
            bounds=herne.SELECTION.bounds,
            expected_interval_hours=24,
        ),
    ),
)
