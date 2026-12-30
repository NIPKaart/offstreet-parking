"""Reusable package objects and reviewed source publications for offline tests."""

from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path

from brussel import Garage as BrusselGarage
from hamburg import ParkAndRide
from liege import Garage as LiegeGarage
from mobidrom import ParkingFeed
from muenster import Garage as MuensterGarage
from odp_amsterdam import Garage
from odp_amsterdam.models import GarageCategory, VehicleType
from odp_gent import ParkingFacility

from app.adapters.netherlands.amsterdam import catalog_record

NRW = Path(__file__).parent / "fixtures/nrw"
PUBLICATIONS = {
    ParkingFeed.PARKING_BIELEFELD: NRW / "bielefeld/20261230T015828Z.json",
    ParkingFeed.PARKING_CONTIPARK: NRW / "contipark/20261230T004125Z.json",
    ParkingFeed.PARKING_DORTMUND: NRW / "dortmund/20261230T010622Z.json",
    ParkingFeed.PR_DORTMUND: NRW / "dortmund-pr/20261230T012602Z.json",
    ParkingFeed.PARKING_DUESSELDORF: NRW / "duesseldorf/20261229T103223Z.json",
    ParkingFeed.PARKING_HERNE: NRW / "herne/20261230T044506Z.json",
    ParkingFeed.PARKING_KOELN: NRW / "koeln/20261229T103226Z.json",
    ParkingFeed.PARKING_WUPPERTAL: NRW / "wuppertal/20261229T234144Z.json",
}


FOLLOW_UPS = {
    ParkingFeed.PARKING_DUESSELDORF: NRW / "duesseldorf/20261229T103359Z.json",
    ParkingFeed.PARKING_KOELN: NRW / "koeln/20261229T103402Z.json",
    ParkingFeed.PARKING_WUPPERTAL: NRW / "wuppertal/20261229T234541Z.json",
}


def garage(**changes: object) -> Garage:
    """Build a small universal-package object at the adapter boundary."""
    return replace(
        Garage(
            garage_id="source-original-ID",
            garage_name="Example P+R",
            source_name="PR-123_ Example P+R (opendata)",
            vehicle=VehicleType.CAR,
            category=GarageCategory.PARK_AND_RIDE,
            state="ok",
            free_space_short=27,
            free_space_long=None,
            short_capacity=120,
            long_capacity=None,
            availability_pct=22.5,
            longitude=4.9,
            latitude=52.37,
            updated_at=datetime(2026, 9, 28, tzinfo=UTC),
        ),
        **changes,
    )


def record() -> dict[str, object]:
    """Return a valid catalog record for delivery recovery tests."""
    return catalog_record(garage())


def gent_facility(**changes: object) -> ParkingFacility:
    """Construct a small universal-package object without provider parsing."""
    return replace(
        ParkingFacility(
            facility_id="https://stad.gent/parking/example",
            name="Example",
            parking_type="carPark",
            longitude=3.72,
            latitude=51.05,
            updated_at=datetime(2026, 10, 13, 10, 3, tzinfo=UTC),
            total_capacity=100,
            free_space=0,
            is_open=True,
            temporary_closed=False,
        ),
        **changes,
    )


def hamburg_facility(**changes: object) -> ParkAndRide:
    """Build a small package DTO with source identity and measurement time."""
    return replace(
        ParkAndRide(
            spot_id="12675697",
            name="Volksdorf",
            park_type="Parkhaus",
            address="Example",
            construction_year=None,
            public_transport_line="U1",
            disabled_parking_spaces=3,
            tickets={},
            url=None,
            free_space=0,
            capacity=357,
            availability_pct=None,
            longitude=10.16169,
            latitude=53.64967,
            updated_at=datetime(2026, 10, 10, 20, tzinfo=UTC),
        ),
        **changes,
    )


def brussel_garage(name: str = "Ecuyer") -> BrusselGarage:
    """Build a portal record with a different Dutch display name."""
    return BrusselGarage(
        garage_id="source-id" if name == "Ecuyer" else "other-id",
        name={"fr": name, "nl": "Schildknaap" if name == "Ecuyer" else name},
        capacity=484,
        provider="Interparking",
        longitude=4.3534189963256225,
        latitude=50.84929700254168,
        updated_at=datetime(2026, 12, 30, tzinfo=UTC),
    )


def liege_garage(name: str = "Parking Cathédrale") -> LiegeGarage:
    """Build a municipal location, including capacity that must stay out of exports."""
    return LiegeGarage(
        garage_id=1272 if name == "Parking Cathédrale" else 28,
        name=name,
        capacity=100,
        charging_stations=2,
        address="",
        municipality="Liège",
        city="Liège",
        provider="Effia",
        schedule="24h/24",
        url="",
        longitude=5.5716,
        latitude=50.6408,
        created_at=None,
        updated_at=None,
    )


def muenster_garage() -> MuensterGarage:
    """Build a garage from the municipal guidance layer."""
    return MuensterGarage(
        garage_id="13",
        name="Parkhaus Bremer Platz",
        ref_name="Bremer Platz",
        status="FREI",
        parking_type="Parkhaus",
        free_space=138,
        total_capacity=287,
        url=None,
        longitude=7.6376,
        latitude=51.9579,
        updated_at=datetime(2026, 12, 30, 13, 19, 12, tzinfo=UTC),
    )
