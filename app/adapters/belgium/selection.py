"""Select reviewed Belgian garages and preserve municipal identities."""

from __future__ import annotations

import logging
from collections import Counter
from typing import TYPE_CHECKING

from app.records import Collection, SourceError

if TYPE_CHECKING:
    from brussel import Garage as BrusselsGarage
    from liege import Garage as LiegeGarage

LOGGER = logging.getLogger(__name__)


def check_names(
    city: str, names: list[str], selected: set[str], excluded: tuple[str, ...]
) -> None:
    """Warn on source changes and require each selected garage exactly once."""
    if any(not isinstance(name, str) or not name.strip() for name in names):
        msg = f"Invalid {city} garage name"
        raise SourceError(msg)
    actual = Counter(names)
    expected = Counter(selected) + Counter(excluded)

    added = sorted((actual - expected).elements())
    missing = sorted((expected - actual).elements())
    if added or missing:
        LOGGER.warning(
            "%s garage names changed. Added %r, missing %r", city, added, missing
        )
    if any(actual[name] != 1 for name in selected):
        msg = f"Missing or ambiguous {city} garage selection"
        raise SourceError(msg)


def garage_catalog(records: list[dict]) -> Collection:
    """Return a complete selection in stable source ID order."""
    records.sort(key=lambda record: record["external_id"])
    return Collection(records, len(records), 1, complete=True)


def garage_record(
    row: BrusselsGarage | LiegeGarage, source_name: str, display_name: str | None = None
) -> dict:
    """Keep the original ID and name and match core's coordinate precision."""
    return {
        "external_id": str(row.garage_id),
        "name": display_name or source_name,
        "source_name": source_name,
        "facility_type": "garage",
        "geometry": {
            "type": "Point",
            "coordinates": [round(row.longitude, 7), round(row.latitude, 7)],
        },
    }
