"""Liège selection and retrieval failures."""

from dataclasses import replace
from unittest import IsolatedAsyncioTestCase
from unittest.mock import patch

from liege import ODPLiege, ODPLiegeError

from app.adapters.belgium.liege import Municipality, is_candidate
from app.adapters.belgium.selection import check_names
from app.records import SourceError
from tests.samples import liege_garage


class LiegeTests(IsolatedAsyncioTestCase):
    """Check municipal garage selection across portal updates."""

    async def test_reject_ambiguous_names(self) -> None:
        """Two portal IDs cannot claim the same reviewed garage."""
        row = liege_garage()
        rows = [row, replace(row, garage_id=2222)]
        with (
            patch("app.adapters.belgium.liege.GARAGES", {"Parking Cathédrale"}),
            patch("app.adapters.belgium.liege.EXCLUDED", ()),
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

    async def test_renamed_garage(self) -> None:
        """A renamed garage must not silently shrink a complete catalog."""
        rows = [liege_garage("Parking de la Cathédrale"), liege_garage("Central Park")]
        with (
            patch(
                "app.adapters.belgium.liege.GARAGES",
                {"Parking Cathédrale", "Central Park"},
            ),
            patch("app.adapters.belgium.liege.EXCLUDED", ()),
            patch.object(ODPLiege, "all_garages", return_value=rows),
            self.assertLogs("app.adapters.belgium.selection") as logs,
            self.assertRaisesRegex(SourceError, "Missing"),
        ):
            await Municipality().collect()
        self.assertIn(
            "Added ['Parking de la Cathédrale'], missing ['Parking Cathédrale']",
            logs.output[0],
        )

    def test_repeated_exclusion(self) -> None:
        """One missing excluded site warns without stopping the catalog."""
        excluded = ("Sauvenière", "Sauvenière")
        with self.assertNoLogs("app.adapters.belgium.selection"):
            check_names("Liège", ["A", *excluded], {"A"}, excluded)
        with self.assertLogs("app.adapters.belgium.selection") as logs:
            check_names("Liège", ["A", "Sauvenière"], {"A"}, excluded)
        self.assertIn("missing ['Sauvenière']", logs.output[0])

    def test_access_change(self) -> None:
        """Review changes to known garages and ignore restricted offers elsewhere."""
        for schedule in (" Sur abonnement 24h/24", "sur réservation 7j/7"):
            with self.subTest(schedule=schedule):
                offer = replace(liege_garage("New"), schedule=schedule)
                self.assertFalse(is_candidate(offer))
                self.assertTrue(is_candidate(replace(offer, schedule="24h/24")))
                with self.assertRaisesRegex(SourceError, "restricted access"):
                    is_candidate(replace(offer, name="Parking Cathédrale"))
