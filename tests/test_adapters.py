"""Verify the adapter contract independently of network and delivery settings."""

import asyncio
import unittest
from dataclasses import replace
from unittest.mock import patch

from app.adapters import ObservationSource
from app.datasets import DATASETS
from app.observations import collect_observations
from app.records import SourceError


class AdapterTests(unittest.TestCase):
    """Keep local capabilities separate from the enabled R2 streams."""

    def test_registered_capabilities(self) -> None:
        """Only adapters with a real observation method can produce readings."""
        expected = {"amsterdam", "gent", "hamburg", "duesseldorf", "wuppertal"}
        for key, dataset in DATASETS.items():
            with self.subTest(key=key):
                self.assertEqual(dataset.supports_observations, key in expected)
                self.assertEqual(
                    isinstance(dataset.source(), ObservationSource), key in expected
                )

    def test_catalog_only(self) -> None:
        """A missing observation stream fails before any provider request."""
        with patch("mobidrom.MOBIDROM.parking_collection") as fetch:
            for key in (
                "koeln",
                "koeln-contipark",
                "dortmund",
                "dortmund-pr",
                "bielefeld",
            ):
                with self.subTest(key=key):
                    self.assertFalse(hasattr(DATASETS[key].source, "observe"))
                    with self.assertRaisesRegex(
                        SourceError, "does not support observations"
                    ):
                        asyncio.run(collect_observations(key))
            fetch.assert_not_called()

    def test_invalid_registration(self) -> None:
        """Reject missing or synchronous methods and unsupported delivery."""

        class SyncCatalog:
            """Invalid synchronous catalog reader."""

            def collect(self) -> None:
                """Registration must not run this method."""
                raise AssertionError

        class SyncObservations:
            """Invalid synchronous observation reader."""

            async def collect(self) -> None:
                """Registration must not run this method."""
                raise AssertionError

            def observe(self) -> None:
                """Registration must not run this method."""
                raise AssertionError

        dataset = DATASETS["gent"]
        for source in (object, SyncCatalog, SyncObservations):
            with self.subTest(source=source), self.assertRaises(TypeError):
                replace(dataset, source=source)
        with self.assertRaises(ValueError):
            replace(dataset, source=DATASETS["koeln"].source)
