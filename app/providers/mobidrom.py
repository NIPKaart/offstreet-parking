"""Validate reviewed MOBIDROM facilities before mapping either stream."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import TYPE_CHECKING

from mobidrom import (
    MOBIDROM,
    MOBIDROMDataError,
    MOBIDROMError,
    ParkingFeed,
    ParkingPublication,
)

from app.records import (
    Collection,
    SourceError,
    timestamp,
    validate_observation,
    validate_record,
)

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path

    from mobidrom import ParkingSite


def read_snapshot(
    path: Path, feed: ParkingFeed, fetched: datetime
) -> ParkingPublication:
    """Parse saved bytes with the same model as the published async client."""
    try:
        return ParkingPublication.from_dict(
            json.loads(path.read_bytes()), resource_url=feed.value, fetched_at=fetched
        )
    except (ValueError, MOBIDROMDataError) as error:
        message = f"{feed} at {timestamp(fetched)}: {error}"
        raise SourceError(message) from error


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


@dataclass(frozen=True, kw_only=True)
class FacilitySelection:
    """Select by source identity, independently of names, points and readings."""

    feed: ParkingFeed
    bounds: tuple[float, float, float, float]
    source_type: str
    facility_type: str
    includes: Callable[[str], bool]
    check: Callable[[ParkingSite], None] | None = None

    def __post_init__(self) -> None:
        """Reject invalid geographic bounds at registration."""
        west, south, east, north = self.bounds
        if not (-180 <= west < east <= 180 and -90 <= south < north <= 90):
            msg = "Invalid reviewed area"
            raise ValueError(msg)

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
        if publication.complete is False:
            msg = f"{context}: incomplete publication"
            raise SourceError(msg)
        validate_ids(publication)

    def _inside(self, site: ParkingSite) -> bool:
        west, south, east, north = self.bounds
        return west <= site.longitude <= east and south <= site.latitude <= north

    def select(self, publication: ParkingPublication) -> tuple[ParkingSite, ...]:
        """Validate the entire response before selecting the current facilities."""
        self._check_source(publication)
        selected = []
        problems = []
        for site in publication.sites:
            if not self.includes(site.id):
                continue
            if not self._inside(site):
                problems.append(f"outside area {site.id!r}")
            if site.type != self.source_type:
                problems.append(f"changed type {site.id!r} to {site.type!r}")
            if not site.name or not site.name.strip():
                problems.append(f"missing name for {site.id!r}")
            if self.check:
                self.check(site)
            selected.append(site)
        if not selected:
            problems.append("empty facility selection")
        if problems:
            context = (
                f"{publication.resource_url} at {timestamp(publication.fetched_at)}"
            )
            msg = f"{context}: {', '.join(problems)}"
            raise SourceError(msg)
        return tuple(sorted(selected, key=lambda site: site.id))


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

    selection: FacilitySelection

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
        """Count the selected records from this publication."""
        sites = await self._sites()
        return Collection(
            self._catalog(sites),
            len(sites),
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
            len(sites),
            1,
            complete=True,
            identity_records=self._catalog(sites),
        )
