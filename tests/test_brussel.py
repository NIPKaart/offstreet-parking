"""Brussels selection and retrieval failures."""

from dataclasses import replace
from unittest import IsolatedAsyncioTestCase
from unittest.mock import patch

from brussel import ODPBrussel, ODPBrusselError

from app.adapters.belgium.brussel import Municipality
from app.adapters.belgium.selection import garage_record
from app.records import SourceError
from tests.samples import brussel_garage


class BrusselTests(IsolatedAsyncioTestCase):
    """Check municipal garage selection across portal updates."""

    async def test_reject_ambiguous_names(self) -> None:
        """Two portal IDs cannot claim the same reviewed garage."""
        row = brussel_garage()
        rows = [row, replace(row, garage_id="another-id")]
        with (
            patch("app.adapters.belgium.brussel.GARAGES", {"Ecuyer"}),
            patch("app.adapters.belgium.brussel.EXCLUDED", ()),
            patch.object(ODPBrussel, "all_garages", return_value=rows),
            self.assertRaisesRegex(SourceError, "ambiguous"),
        ):
            await Municipality().collect()

    async def test_incomplete_collection(self) -> None:
        """Pass the package's completeness failure to the collector."""
        with (
            patch.object(ODPBrussel, "all_garages", side_effect=ODPBrusselError),
            self.assertRaisesRegex(SourceError, "retrieval failed"),
        ):
            await Municipality().collect()

    def test_portal_refresh(self) -> None:
        """Keep the original ID without turning projection noise into a move."""
        current = brussel_garage()
        previous = replace(
            current,
            garage_id="previous-id",
            longitude=4.353418996124563,
            latitude=50.84929700393285,
        )
        self.assertEqual(
            garage_record(previous, "Ecuyer", "Schildknaap"),
            garage_record(current, "Ecuyer", "Schildknaap")
            | {"external_id": "previous-id"},
        )

    async def test_new_candidate(self) -> None:
        """Report an unreviewed name without exporting it."""
        rows = [brussel_garage(), brussel_garage("New")]
        with (
            patch("app.adapters.belgium.brussel.GARAGES", {"Ecuyer"}),
            patch("app.adapters.belgium.brussel.EXCLUDED", ()),
            patch.object(ODPBrussel, "all_garages", return_value=rows),
            self.assertLogs("app.adapters.belgium.selection") as logs,
        ):
            result = await Municipality().collect()
        self.assertIn("Added ['New']", logs.output[0])
        self.assertEqual([r["source_name"] for r in result.records], ["Ecuyer"])
