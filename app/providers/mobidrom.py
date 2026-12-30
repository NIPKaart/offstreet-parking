"""Check an independently reviewed garage selection before mapping either stream."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from types import MappingProxyType
from typing import TYPE_CHECKING

from mobidrom import MOBIDROM, MOBIDROMError, ParkingFeed

from app.records import (
    Collection,
    SourceError,
    timestamp,
    validate_observation,
    validate_record,
)

if TYPE_CHECKING:
    from collections.abc import Mapping

    from mobidrom import ParkingPublication, ParkingSite


def validate_ids(publication: ParkingPublication) -> None:
    """Reject ambiguous source identities before indexing or filtering."""
    context = f"{publication.resource_url} at {timestamp(publication.fetched_at)}"
    if duplicates := publication.duplicate_ids:
        msg = f"{context}: duplicate IDs {sorted(duplicates)}"
        raise SourceError(msg)
    for row in publication.sites:
        if row.id != row.id.strip() or len(row.id) > 255:
            msg = f"{context}: invalid ID {row.id!r}"
            raise SourceError(msg)


@dataclass(frozen=True)
class ReviewedGarages:
    """One distribution and reviewed bounds in west/south/east/north order."""

    feed: ParkingFeed
    bounds: tuple[float, float, float, float]
    expected: Mapping[str, str]
    excluded: frozenset[str] = frozenset()
    require_full_roster: bool = False
    source_type: str = "carPark"
    allow_unlisted: bool = False

    def __post_init__(self) -> None:
        """Require a nonempty reference independent of the current response."""
        west, south, east, north = self.bounds
        if not (-180 <= west < east <= 180 and -90 <= south < north <= 90):
            msg = "Invalid reviewed area"
            raise ValueError(msg)
        if not self.expected or self.excluded.intersection(self.expected):
            msg = "Missing or conflicting reviewed IDs"
            raise ValueError(msg)

        object.__setattr__(self, "expected", MappingProxyType(dict(self.expected)))

    async def fetch(self, client: MOBIDROM) -> tuple[ParkingSite, ...]:
        """Read only the chosen resource and keep request context on failure."""
        started = datetime.now(UTC)
        try:
            publication = await client.parking_collection(self.feed)
        except MOBIDROMError as error:
            msg = f"{self.feed} at {timestamp(started)}: {error}"
            raise SourceError(msg) from error
        return self.select(publication)

    def _check_source(self, publication: ParkingPublication) -> None:
        context = f"{publication.resource_url} at {timestamp(publication.fetched_at)}"
        if publication.resource_url != self.feed:
            msg = f"{context}: expected source {self.feed}"
            raise SourceError(msg)
        if (
            self.feed == ParkingFeed.PARKING_NRW
            and publication.publication_time is None
        ):
            msg = f"{context}: missing bundle publication time"
            raise SourceError(msg)
        validate_ids(publication)
        if self.require_full_roster:
            actual = {site.id for site in publication.sites}
            if actual != self.expected.keys() | self.excluded:
                msg = f"{context}: municipal roster changed"
                raise SourceError(msg)

    def select(self, publication: ParkingPublication) -> tuple[ParkingSite, ...]:
        """Return all reviewed sites or reject the whole fetch before mapping."""
        self._check_source(publication)
        west, south, east, north = self.bounds
        selected = {}
        problems = []
        for site in publication.sites:
            inside = west <= site.longitude <= east and south <= site.latitude <= north
            if site.id not in self.expected:
                if inside and not self.allow_unlisted and site.id not in self.excluded:
                    problems.append(f"new candidate {site.id!r}")
                continue
            if not inside:
                problems.append(f"outside area {site.id!r}")
            if site.name != self.expected[site.id]:
                problems.append(f"renamed {site.id!r} to {site.name!r}")
            if site.type != self.source_type:
                problems.append(f"changed type {site.id!r} to {site.type!r}")
            selected[site.id] = site
        if missing := self.expected.keys() - selected.keys():
            problems.append(f"missing IDs {sorted(missing)}")
        if problems:
            context = (
                f"{publication.resource_url} at {timestamp(publication.fetched_at)}"
            )
            msg = f"{context}: {', '.join(problems)}"
            raise SourceError(msg)
        return tuple(selected[key] for key in sorted(selected))


def catalog_record(row: ParkingSite, kind: str = "garage") -> dict:
    """Preserve source identity and GeoJSON order independently of counts."""
    if not row.name:
        raise ValueError(row.id)
    record = {
        "external_id": row.id,
        "name": row.name.strip(),
        "source_name": row.name,
        "facility_type": kind,
        "geometry": {
            "type": "Point",
            "coordinates": [row.longitude, row.latitude],
        },
    }
    validate_record(record)
    return record


def observation(row: ParkingSite) -> dict:
    """Keep the source clock, closure flag and general counts separate."""
    total = row.number_of_spaces or None
    free = row.available_spaces
    opened = row.is_open_now
    status = None
    if opened is False:
        status = "closed"
    elif total is not None and free is not None:
        status = "counting"
    elif opened is True:
        status = "open"
    record = {
        "external_id": row.id,
        "observed_at": timestamp(row.last_update),
        "source_state": "ok",
        "status": status,
        "capacity": total,
        "available": free if total is not None else None,
    }
    validate_observation(record)
    return record


class MobidromCatalog:
    """Validate the full reviewed selection before building a catalog."""

    garages: ReviewedGarages
    facility_type = "garage"

    def __init__(self, snapshot: ParkingPublication | None = None) -> None:
        """Optionally replay a saved response for local review."""
        self.snapshot = snapshot

    async def _sites(self) -> tuple[ParkingSite, ...]:
        if self.snapshot is not None:
            return self.garages.select(self.snapshot)
        async with MOBIDROM() as client:
            return await self.garages.fetch(client)

    async def collect(self) -> Collection:
        """Only the independently reviewed set has a known total."""
        sites = await self._sites()
        return Collection(
            [catalog_record(site, self.facility_type) for site in sites],
            len(self.garages.expected),
            1,
            complete=True,
        )


class MobidromObservations(MobidromCatalog):
    """Provide observations only for selections with reviewed reading semantics."""

    async def observe(self) -> Collection:
        """Preserve each source clock, even when it regresses or is absent."""
        sites = await self._sites()
        return Collection(
            [observation(site) for site in sites],
            len(self.garages.expected),
            1,
            complete=True,
            identity_records=[
                catalog_record(site, self.facility_type) for site in sites
            ],
        )
