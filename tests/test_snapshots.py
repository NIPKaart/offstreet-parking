"""Review deterministic catalog and observation exports for every adapter."""

import asyncio
import json
from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID

import pytest
from syrupy.extensions.json import JSONSnapshotExtension

from app.datasets import DATASETS
from app.export import export_dataset
from app.observations import export_observations
from app.records import validate_observation, validate_record

if TYPE_CHECKING:
    from pathlib import Path

    from syrupy import SnapshotAssertion

    from app.datasets import Dataset


def check_envelope(key: str, payload: dict, clock: str) -> set[str]:
    """Require one record per identity and a timezone-aware retrieval clock."""
    assert payload["dataset"] == key
    assert payload["selection"] == DATASETS[key].selection
    assert payload["records"]
    ids = {row["external_id"] for row in payload["records"]}
    assert len(ids) == len(payload["records"]) == payload["source_count"]
    UUID(payload.pop("delivery_id"))
    assert datetime.fromisoformat(payload.pop(clock)).utcoffset() is not None
    return ids


def check_catalog(key: str, catalog: dict) -> set[str]:
    """Check location and completeness independently of snapshot updates."""
    assert catalog["format"] == "nipkaart-offstreet-catalog-3"
    assert catalog["complete"] is True
    source = DATASETS[key].description
    assert catalog["source"] == source.as_dict()
    west, south, east, north = source.bounds
    for row in catalog["records"]:
        validate_record(row)
        lon, lat = row["geometry"]["coordinates"]
        assert west <= lon <= east
        assert south <= lat <= north
    return check_envelope(key, catalog, "retrieved_at")


@pytest.mark.parametrize("code", sorted(DATASETS))
def test_exports(
    offline_dataset: Dataset, tmp_path: Path, snapshot: SnapshotAssertion
) -> None:
    """Compare every field except generated delivery IDs and retrieval times."""
    code = offline_dataset.code
    path = tmp_path / "catalog.json"
    asyncio.run(export_dataset(code, path))
    catalog = json.loads(path.read_bytes())
    ids = check_catalog(code, catalog)
    result = {"catalog": catalog}
    if offline_dataset.supports_observations:
        path = tmp_path / "observations.json"
        asyncio.run(export_observations(code, path))
        observations = json.loads(path.read_bytes())
        assert check_envelope(code, observations, "fetched_at") == ids
        if "identity_records" in observations:
            assert observations["format"] == "nipkaart-offstreet-observations-3"
            assert observations["identity_records"] == catalog["records"]
        else:
            assert observations["format"] == "nipkaart-offstreet-observations-2"
        for record in observations["records"]:
            validate_observation(record)
        result["observations"] = observations
    assert result == snapshot.use_extension(JSONSnapshotExtension)
