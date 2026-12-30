"""Check municipal names before filtering the full publication."""

import logging
from collections import Counter

from app.records import SourceError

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
