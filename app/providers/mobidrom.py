"""Validate reviewed MOBIDROM facilities before mapping either stream."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from enum import Enum, auto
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
        if not row.id or row.id != row.id.strip() or len(row.id) > 255:
            msg = f"{context}: invalid ID {row.id!r}"
            raise SourceError(msg)


class Roster(Enum):
    """Choose which changes outside the selected IDs require another review."""

    FULL_FEED = auto()  # All IDs, including exclusions, must remain present.
    FULL_AREA = auto()  # Require that same equality inside the reviewed bounds.
    AREA = auto()  # Block new candidates inside the bounds.
    FIXED_IDS = auto()  # Only the selected IDs must remain present.


@dataclass(frozen=True)
class ReviewedSite:
    """Pin only the identity and access evidence used in the review."""

    name: str
    point: tuple[float, float] | None = None
    address: str | None = None
    access: tuple[str, ...] | None = None
    hours: tuple[str, ...] | None = None
    temporary_closed: bool | None = None

    def changes(self, site: ParkingSite) -> list[str]:
        """Compare exact source fields independently of live measurements."""
        problems = []
        if site.name != self.name:
            problems.append(f"renamed {site.id!r} to {site.name!r}")
        for field, expected, actual in (
            ("point", self.point, (site.longitude, site.latitude)),
            ("address", self.address, site.location_descriptor),
            ("access", self.access, site.specific_access_information),
            ("hours", self.hours, site.opening_times_description),
            ("temporary closure", self.temporary_closed, site.temporary_closed),
        ):
            if expected is not None and actual != expected:
                problems.append(f"changed {field} for {site.id!r}")
        return problems


@dataclass(frozen=True, kw_only=True)
class ReviewedSelection:
    """Bind one source and facility type to an independently reviewed set."""

    feed: ParkingFeed
    bounds: tuple[float, float, float, float]
    roster: Roster
    source_type: str
    facility_type: str
    expected: Mapping[str, ReviewedSite]
    excluded: frozenset[str] = frozenset()

    def __post_init__(self) -> None:
        """Require a nonempty reference independent of the current response."""
        west, south, east, north = self.bounds
        if not (-180 <= west < east <= 180 and -90 <= south < north <= 90):
            msg = "Invalid reviewed area"
            raise ValueError(msg)
        if not self.expected or self.excluded.intersection(self.expected):
            msg = "Missing or conflicting reviewed IDs"
            raise ValueError(msg)

        if not isinstance(self.roster, Roster):
            msg = "Unknown roster policy"
            raise TypeError(msg)
        if self.source_type == "other" and any(
            row.point is None or not row.address for row in self.expected.values()
        ):
            msg = "Generic source types require a reviewed point and address"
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
            self.feed in (ParkingFeed.PARKING_NRW, ParkingFeed.PR_NRW)
            and publication.publication_time is None
        ):
            msg = f"{context}: missing bundle publication time"
            raise SourceError(msg)
        validate_ids(publication)

    def _inside(self, site: ParkingSite) -> bool:
        west, south, east, north = self.bounds
        return west <= site.longitude <= east and south <= site.latitude <= north

    def _check_roster(self, publication: ParkingPublication) -> None:
        if self.roster not in (Roster.FULL_FEED, Roster.FULL_AREA):
            return
        actual = {
            site.id
            for site in publication.sites
            if self.roster is Roster.FULL_FEED or self._inside(site)
        }
        reviewed = self.expected.keys() | self.excluded
        if actual != reviewed:
            msg = (
                f"{publication.resource_url} at {timestamp(publication.fetched_at)}: "
                f"roster changed, missing {sorted(reviewed - actual)}, "
                f"new {sorted(actual - reviewed)}"
            )
            raise SourceError(msg)

    def select(self, publication: ParkingPublication) -> tuple[ParkingSite, ...]:
        """Check all identities before deciding which rows enter the catalog."""
        self._check_source(publication)
        self._check_roster(publication)
        selected = {}
        problems = []
        for site in publication.sites:
            review = self.expected.get(site.id)
            if review is None:
                if (
                    self.roster is Roster.AREA
                    and site.id not in self.excluded
                    and self._inside(site)
                ):
                    problems.append(f"new candidate {site.id!r}")
                continue
            if not self._inside(site):
                problems.append(f"outside area {site.id!r}")
            problems.extend(review.changes(site))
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


def catalog_record(row: ParkingSite, kind: str) -> dict:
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

    selection: ReviewedSelection

    def __init__(self, snapshot: ParkingPublication | None = None) -> None:
        """Optionally replay a saved response for local review."""
        self.snapshot = snapshot

    async def _sites(self) -> tuple[ParkingSite, ...]:
        if self.snapshot is not None:
            return self.selection.select(self.snapshot)
        async with MOBIDROM() as client:
            return await self.selection.fetch(client)

    def _catalog(self, sites: tuple[ParkingSite, ...]) -> list[dict]:
        """Map the same reviewed identities for catalogs and observations."""
        return [catalog_record(site, self.selection.facility_type) for site in sites]

    async def collect(self) -> Collection:
        """Only the independently reviewed set has a known total."""
        sites = await self._sites()
        return Collection(
            self._catalog(sites),
            len(self.selection.expected),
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
            len(self.selection.expected),
            1,
            complete=True,
            identity_records=self._catalog(sites),
        )
