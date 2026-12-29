"""Replay saved NRW Parking Light snapshots locally. See docs/nrw-parking.md."""

import argparse
import json
import re
from datetime import UTC, datetime, timedelta
from pathlib import Path
from statistics import median

from app.records import (
    capacity,
    timestamp,
    validate_observation,
    validate_record,
    validate_text,
)

# Check both the feed and the local evidence before revisiting these IDs.
ON_HOLD = {
    "duesseldorf": {"26[PH 26 - Luisenstraße]", "47[PH 47 - Rheinterrasse]"},
    "koeln": {"PH03"},
}


def facility_type(city: str, row: dict) -> str | None:
    """Select candidates using the evidence and review holds in the trial notes."""
    identity = row["id"]
    if row["type"] != "carPark" or identity in ON_HOLD[city]:
        return None
    if city == "koeln":
        if identity in {"D_P001", "D_P002", "D_P004", "D_P006"} or re.fullmatch(
            r"PH[0-9]{2}", identity
        ):
            return "garage"
        return None
    if "P+R" in row["name"] or "Park and Ride" in (row.get("description") or ""):
        return "park_and_ride"
    if row["name"].startswith("PH ") or identity == "103[Heerdt]":
        return "garage"
    return None


def observation(row: dict) -> dict:
    """Keep the source clock, closure flag and general counts separate."""
    updated = row.get("lastUpdate")
    total = capacity(row.get("numberOfSpaces")) or None
    free = capacity(row.get("availableSpaces"))
    opened = row.get("isOpenNow")
    if opened is not None and not isinstance(opened, bool):
        raise TypeError(opened)
    status = None
    if opened is False:
        status = "closed"
    elif total is not None and free is not None:
        status = "counting"
    elif opened is True:
        status = "open"
    record = {
        "external_id": row["id"],
        "observed_at": timestamp(
            datetime.fromisoformat(updated) if updated is not None else None
        ),
        "source_state": "ok",
        "status": status,
        "capacity": total,
        "available": free if total is not None else None,
    }
    validate_observation(record)
    return record


def trial(city: str, sites: list[dict]) -> tuple[list[dict], list[dict]]:
    """Map one snapshot into paired record lists without asserting completeness."""
    seen = set()
    for row in sites:
        identity = row["id"]
        validate_text(identity)
        if identity in seen or identity != identity.strip() or len(identity) > 255:
            raise ValueError(identity)
        seen.add(identity)

    catalog, observations = [], []
    for row in sorted(sites, key=lambda site: site["id"]):
        kind = facility_type(city, row)
        if kind is None:
            continue
        point = row["locationAndDimension"]["coordinatesForDisplay"]
        record = {
            "external_id": row["id"],
            "name": row["name"].strip(),
            "source_name": row["name"],
            "facility_type": kind,
            "geometry": {
                "type": "Point",
                "coordinates": [point["longitude"], point["latitude"]],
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


def main() -> None:
    """Print a local JSON result per UTC-named file, in retrieval order."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("city", choices=tuple(ON_HOLD))
    parser.add_argument("files", type=Path, nargs="+")
    args = parser.parse_args()
    previous = {}
    for path in sorted(args.files, key=lambda file: file.stem):
        fetched = datetime.strptime(path.stem, "%Y%m%dT%H%M%SZ").replace(tzinfo=UTC)
        sites = json.loads(path.read_bytes())["parkingPublicationLight"]["parkingSite"]
        catalog, observations = trial(args.city, sites)
        metrics, previous = compare(observations, fetched, previous)
        result = {
            "fetched_at": timestamp(fetched),
            "source_rows": len(sites),
            "source_free": sum(i.get("availableSpaces") is not None for i in sites),
            "selected": len(catalog),
            **metrics,
            "catalog": catalog,
            "observations": observations,
        }
        print(json.dumps(result, allow_nan=False))


if __name__ == "__main__":
    main()
