"""Provide reviewed inputs for every dataset contract test."""

from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING
from unittest.mock import patch

import pytest

from app.datasets import DATASETS
from app.providers.mobidrom import MobidromCatalog, read_snapshot
from tests import test_catalog, test_gent, test_hamburg

if TYPE_CHECKING:
    from contextlib import AbstractContextManager


def offline_source(key: str) -> AbstractContextManager:
    """Replace only the upstream request, keeping the real export path."""
    dataset = DATASETS[key]
    module = dataset.source.__module__
    if key == "nl-amsterdam-garages":
        return patch(
            f"{module}.fetch_car_garages", return_value=[test_catalog.garage()]
        )
    if key in {"be-gent-parking", "de-hamburg-pr"}:
        fixtures = test_gent if key == "be-gent-parking" else test_hamburg
        rows = [fixtures.facility()]
        if key == "be-gent-parking":
            rows.append(
                test_gent.facility(
                    facility_id="https://stad.gent/parking/unknown",
                    name="Unknown readings",
                    free_space=None,
                    total_capacity=None,
                    updated_at=None,
                    is_open=None,
                    temporary_closed=None,
                )
            )
        result = fixtures.SourceCollection(rows, len(rows), 1, complete=True)
        return patch(f"{module}.fetch_collection", return_value=result)
    if not issubclass(dataset.source, MobidromCatalog):
        pytest.fail(f"{key}: add an offline source fixture")
    folder = {
        "de-koeln-contipark": "contipark",
        "de-koeln-garages": "koeln",
        "de-bielefeld-garages": "bielefeld",
        "de-dortmund-garages": "dortmund",
        "de-dortmund-pr": "dortmund-pr",
        "de-duesseldorf-garages": "duesseldorf",
        "de-wuppertal-garages": "wuppertal",
    }.get(key)
    if not folder:
        pytest.fail(f"{key}: register a reviewed MOBIDROM fixture")
    paths = sorted((Path(__file__).parent / "fixtures/nrw" / folder).glob("*.json"))
    if not paths:
        pytest.fail(f"{key}: missing MOBIDROM publication in {folder}")
    path = paths[0]
    publication = read_snapshot(
        path, dataset.source.selection.feed, datetime.fromisoformat(path.stem)
    )
    return patch("mobidrom.MOBIDROM.parking_collection", return_value=publication)
