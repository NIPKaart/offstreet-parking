"""Liège selection and retrieval failures."""

from dataclasses import replace
from unittest import IsolatedAsyncioTestCase
from unittest.mock import patch

from liege import ODPLiege, ODPLiegeError

from app.adapters.belgium.liege import Municipality
from app.records import SourceError
from tests.samples import liege_garage


class LiegeTests(IsolatedAsyncioTestCase):
    """Check municipal garage selection across portal updates."""

    async def test_reject_ambiguous_names(self) -> None:
        """Two portal IDs cannot claim the same reviewed garage."""
        row = liege_garage()
        rows = [row, replace(row, garage_id=2222)]
        with (
            patch.object(ODPLiege, "all_garages", return_value=rows),
            self.assertRaisesRegex(SourceError, "ambiguous"),
        ):
            await Municipality().collect()

    async def test_incomplete_collection(self) -> None:
        """Pass the package's completeness failure to the collector."""
        with (
            patch.object(ODPLiege, "all_garages", side_effect=ODPLiegeError),
            self.assertRaisesRegex(SourceError, "retrieval failed"),
        ):
            await Municipality().collect()
