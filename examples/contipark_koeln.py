"""Export a local Contipark Köln catalog without occupancy."""

from typing import TYPE_CHECKING

from app.datasets import DATASETS
from examples.garage_catalog import export_garages, run

if TYPE_CHECKING:
    from pathlib import Path

DATASET = DATASETS["de-koeln-contipark"]


async def export_catalog(output: Path, snapshot: Path | None = None) -> int:
    """Validate all identities before replacing the local file."""
    return await export_garages(DATASET, output, snapshot)


if __name__ == "__main__":
    run(DATASET, __doc__)
