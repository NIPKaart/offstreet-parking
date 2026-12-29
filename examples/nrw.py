"""Replay saved NRW Parking Light snapshots locally. See docs/nrw-parking.md."""

from __future__ import annotations

import argparse
import json
import re
from datetime import UTC, datetime, timedelta
from pathlib import Path
from statistics import median
from typing import TYPE_CHECKING

from mobidrom import MOBIDROMDataError, ParkingFeed, ParkingPublication, ParkingSite

from app.records import (
    SourceError,
    timestamp,
    validate_observation,
    validate_record,
    validate_text,
)

if TYPE_CHECKING:
    from collections.abc import Iterator


FEEDS = {
    "duesseldorf": ParkingFeed.PARKING_DUESSELDORF,
    "koeln": ParkingFeed.PARKING_KOELN,
}

ADDITIVE_METRICS = (
    "selected",
    "without_capacity",
    "dated_free",
    "older_than_10m",
    "comparable",
    "changed",
)

# Check both the feed and the local evidence before revisiting these IDs.
ON_HOLD = {
    "duesseldorf": {"26[PH 26 - Luisenstraße]", "47[PH 47 - Rheinterrasse]"},
    "koeln": {"PH03"},
}


def facility_type(city: str, row: ParkingSite) -> str | None:
    """Select candidates using the evidence and review holds in the trial notes."""
    identity = row.id
    if row.type != "carPark" or identity in ON_HOLD[city]:
        return None
    if city == "koeln":
        if identity in {"D_P001", "D_P002", "D_P004", "D_P006"} or re.fullmatch(
            r"PH[0-9]{2}", identity
        ):
            return "garage"
        return None
    name = row.name or ""
    if "P+R" in name or "Park and Ride" in (row.description or ""):
        return "park_and_ride"
    if name.startswith("PH ") or identity == "103[Heerdt]":
        return "garage"
    return None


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
    """Check all rows before selection or indexing by source ID."""
    if duplicates := publication.duplicate_ids:
        message = f"Duplicate IDs in {publication.resource_url}: {sorted(duplicates)}"
        raise SourceError(message)
    for row in publication.sites:
        validate_text(row.id)
        if row.id != row.id.strip() or len(row.id) > 255:
            raise ValueError(row.id)


def trial(city: str, publication: ParkingPublication) -> tuple[list[dict], list[dict]]:
    """Reject ambiguous IDs before filtering. The result is only a local sample."""
    validate_ids(publication)
    catalog, observations = [], []
    for row in sorted(publication.sites, key=lambda site: site.id):
        kind = facility_type(city, row)
        if kind is None:
            continue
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
        catalog.append(record)
        observations.append(observation(row))
    if not catalog:
        message = "No NRW facilities selected"
        raise ValueError(message)
    return catalog, observations


def compare(
    observations: list[dict], fetched: datetime, previous: dict[str, int]
) -> tuple[dict, dict[str, int]]:
    """Measure count coverage and change without deciding public availability."""
    counts = {}
    ages = []
    for item in observations:
        observed = item["observed_at"]
        age = fetched - datetime.fromisoformat(observed) if observed else None
        if age is not None and age < -timedelta(minutes=5):
            raise ValueError(observed)
        if item["available"] is not None:
            counts[item["external_id"]] = item["available"]
            if age is not None:
                ages.append(age)
    common = counts.keys() & previous.keys()
    return {
        "without_capacity": sum(i["capacity"] is None for i in observations),
        "with_free": len(counts),
        "dated_free": len(ages),
        "median_age_s": median(ages).total_seconds() if ages else None,
        "older_than_10m": sum(age > timedelta(minutes=10) for age in ages),
        "comparable": len(common),
        "changed": sum(counts[key] != previous[key] for key in common),
    }, counts


def replay(city: str, files: list[Path]) -> Iterator[dict]:
    """Yield snapshots in UTC order, comparing only adjacent retrievals."""
    seen = set()
    previous = {}
    for path in sorted(files, key=lambda file: file.stem):
        fetched = datetime.strptime(path.stem, "%Y%m%dT%H%M%SZ").replace(tzinfo=UTC)
        if fetched in seen:
            message = f"Duplicate retrieval time: {fetched}"
            raise ValueError(message)
        seen.add(fetched)
        publication = read_snapshot(path, FEEDS[city], fetched)
        catalog, observations = trial(city, publication)
        metrics, previous = compare(observations, fetched, previous)
        yield {
            "fetched_at": timestamp(fetched),
            "publication_time": publication.raw["parkingPublicationLight"].get(
                "publicationTime"
            ),
            "complete": publication.complete,
            "source_rows": publication.received_count,
            "source_free": sum(
                i.available_spaces is not None for i in publication.sites
            ),
            "selected": len(catalog),
            **metrics,
            "catalog": catalog,
            "observations": observations,
        }


def summarize(results: Iterator[dict]) -> dict:
    """Pool individual readings and compare source clocks even without counts."""
    by_type = {"garage": set(), "park_and_ride": set()}
    shared = None
    sizes, reported, ages = [], [], []
    previous = {}
    totals = dict.fromkeys(ADDITIVE_METRICS, 0)
    totals.update(time_pairs=0, clock_regressions=0)
    for result in results:
        sizes.append(result["source_rows"])
        reported.append(result["source_free"])
        for key in ADDITIVE_METRICS:
            totals[key] += result[key]
        for site in result["catalog"]:
            by_type[site["facility_type"]].add(site["external_id"])
        ids = {site["external_id"] for site in result["catalog"]}
        shared = ids if shared is None else shared & ids
        current = {
            item["external_id"]: datetime.fromisoformat(item["observed_at"])
            for item in result["observations"]
            if item["observed_at"] is not None
        }
        common = current.keys() & previous.keys()
        totals["time_pairs"] += len(common)
        totals["clock_regressions"] += sum(
            current[key] < previous[key] for key in common
        )
        fetched = datetime.fromisoformat(result["fetched_at"])
        ages.extend(
            fetched - current[item["external_id"]]
            for item in result["observations"]
            if item["available"] is not None and item["observed_at"] is not None
        )
        previous = current
    return {
        "polls": len(sizes),
        "source_rows": [min(sizes), max(sizes)],
        "source_free": [min(reported), max(reported)],
        "distinct": {kind: len(ids) for kind, ids in by_type.items()},
        "present_every_poll": len(shared or set()),
        **totals,
        "median_age_s": median(ages).total_seconds() if ages else None,
    }


def main() -> None:
    """Print one JSON line per snapshot or a single summary for the series."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("city", choices=tuple(ON_HOLD))
    parser.add_argument("files", type=Path, nargs="+")
    parser.add_argument(
        "--summary", action="store_true", help="Aggregate all snapshots for one city"
    )
    args = parser.parse_args()
    results = replay(args.city, args.files)
    if args.summary:
        print(json.dumps(summarize(results), allow_nan=False))
        return
    for result in results:
        print(json.dumps(result, allow_nan=False))


if __name__ == "__main__":
    main()
