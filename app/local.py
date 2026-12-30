"""Build local offstreet deliveries without R2 access."""

from typing import TYPE_CHECKING

from app.export import collect_catalog, encode, write_payload
from app.observations import collect_observations

if TYPE_CHECKING:
    from pathlib import Path


async def prepare(
    city: str, kind: str, snapshot: Path | None, output: Path | None
) -> int:
    """Apply the same validation and serialization for checks and atomic exports."""
    fetch = collect_observations if kind == "observations" else collect_catalog
    payload = await fetch(city, snapshot)
    if output is None:
        encode(payload)
    else:
        write_payload(payload, output)
    return payload["source_count"]
