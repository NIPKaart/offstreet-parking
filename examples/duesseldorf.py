"""Export a local Düsseldorf catalog and observations from a single response."""

from typing import TYPE_CHECKING

from app.datasets import DATASETS
from examples.garage_pair import export_garages, run

if TYPE_CHECKING:
    from pathlib import Path

DATASET = DATASETS["de-duesseldorf-garages"]


async def export_pair(directory: Path, snapshot: Path | None = None) -> int:
    """Export the municipal garage selection."""
    return await export_garages(DATASET, directory, snapshot)


def main() -> None:
    """Keep Düsseldorf out of the scheduler and the R2 collector."""
    run(DATASET, __doc__)


if __name__ == "__main__":
    main()
