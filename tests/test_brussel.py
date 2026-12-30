"""Brussels selection and retrieval failures."""

import asyncio
from unittest.mock import patch

import pytest
from brussel import ODPBrussel, ODPBrusselError

from app.adapters.belgium.brussel import Municipality
from app.records import SourceError
from tests.samples import brussel_garage


def test_reject_ambiguous_names() -> None:
    """Two portal IDs cannot claim the same reviewed garage."""
    other = brussel_garage()
    other.garage_id = "another-id"
    with (
        patch.object(ODPBrussel, "all_garages", return_value=[brussel_garage(), other]),
        pytest.raises(SourceError, match="ambiguous"),
    ):
        asyncio.run(Municipality().collect())


def test_incomplete_collection() -> None:
    """Pass the package's completeness failure to the collector."""
    with (
        patch.object(ODPBrussel, "all_garages", side_effect=ODPBrusselError),
        pytest.raises(SourceError, match="retrieval failed"),
    ):
        asyncio.run(Municipality().collect())
