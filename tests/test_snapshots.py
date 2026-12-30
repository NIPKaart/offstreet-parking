"""Review deterministic catalog and observation exports for every adapter."""

import asyncio
import json
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING
from unittest.mock import patch

import pytest
from syrupy.extensions.json import JSONSnapshotExtension

from app.datasets import DATASETS
from app.export import export_dataset
from app.observations import collect_observations
from app.providers.mobidrom import MobidromCatalog
from examples.nrw import read_snapshot
from tests import test_catalog, test_gent, test_hamburg

if TYPE_CHECKING:
    from contextlib import AbstractContextManager

    from syrupy import SnapshotAssertion


def offline_source(key: str) -> AbstractContextManager:
    """Replace only the upstream request, keeping the real export path."""
    dataset = DATASETS[key]
    module = dataset.source.__module__
    if key == "amsterdam":
        return patch(
            f"{module}.fetch_car_garages", return_value=[test_catalog.garage()]
        )
    if key in {"gent", "hamburg"}:
        fixtures = test_gent if key == "gent" else test_hamburg
        result = fixtures.SourceCollection([fixtures.facility()], 1, 1, complete=True)
        return patch(f"{module}.fetch_collection", return_value=result)
    if not issubclass(dataset.source, MobidromCatalog):
        raise TypeError(key)
    folder = "contipark" if key == "koeln-contipark" else key
    path = min((Path(__file__).parent / "fixtures/nrw" / folder).glob("*.json"))
    publication = read_snapshot(
        path, dataset.source.selection.feed, datetime.fromisoformat(path.stem)
    )
    return patch("mobidrom.MOBIDROM.parking_collection", return_value=publication)


@pytest.mark.parametrize("key", sorted(DATASETS))
def test_exports(key: str, tmp_path: Path, snapshot: SnapshotAssertion) -> None:
    """Compare every field except generated delivery IDs and retrieval times."""
    with offline_source(key):
        path = tmp_path / "catalog.json"
        asyncio.run(export_dataset(key, path))
        catalog = json.loads(path.read_bytes())
        del catalog["delivery_id"], catalog["retrieved_at"]
        result = {"catalog": catalog}
        if DATASETS[key].supports_observations:
            observations = asyncio.run(collect_observations(key))
            del observations["delivery_id"], observations["fetched_at"]
            result["observations"] = observations
    assert result == snapshot.use_extension(JSONSnapshotExtension)
