"""Structural contracts for offstreet adapters."""

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from app.records import Collection


class CatalogSource(Protocol):
    """Produce a complete selection with stable facility identities."""

    async def collect(self) -> Collection:
        """Retrieve the catalog or raise without delivering partial data."""


@runtime_checkable
class ObservationSource(CatalogSource, Protocol):
    """Optionally provide readings for the same facility identities."""

    async def observe(self) -> Collection:
        """Keep missing values and source timestamps unknown."""
