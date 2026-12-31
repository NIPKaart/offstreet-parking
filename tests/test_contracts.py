"""Enforce shared registry and export guarantees for every registered dataset."""

import asyncio
import json
import re
import socket
from dataclasses import replace
from typing import TYPE_CHECKING
from unittest.mock import MagicMock, patch
from urllib.parse import urlsplit

import pytest
from pytest_socket import SocketBlockedError

from app.datasets import DATASETS
from app.delivery import deliver_observations, run_once
from app.export import export_dataset
from app.observations import export_observations
from app.providers.mobidrom import MobidromCatalog
from app.records import SourceError

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path

    from app.datasets import Dataset
    from app.records import Collection


def test_offline_by_default() -> None:
    """Fail if the suite can open Internet sockets, without making a request."""
    for family in (socket.AF_INET, socket.AF_INET6):
        with (
            pytest.warns(UserWarning, match="socket.socket"),
            pytest.raises(SocketBlockedError),
            socket.socket(family),
        ):
            pytest.fail("Internet sockets must be disabled")


def test_registry() -> None:
    """Selections are unique within a distribution, not across unrelated feeds."""
    assert DATASETS
    selections = {}
    for code, item in DATASETS.items():
        assert code == item.code
        key = (item.description.source_url, item.selection)
        assert key not in selections, f"{code} duplicates {selections[key]} for {key}"
        selections[key] = code


@pytest.mark.parametrize("code", sorted(DATASETS))
def test_registration(code: str) -> None:
    """Check source attribution, area identifiers and observation policy."""
    dataset = DATASETS[code]
    source = dataset.description
    assert re.fullmatch(r"[a-z]{2}(?:-[a-z0-9]+)+", code)
    assert code.startswith(f"{source.country.lower()}-")
    assert re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", dataset.selection)
    for field in ("name", "publisher", "attribution", "municipality_name"):
        assert getattr(source, field).strip(), field
    for url in (source.source_url, source.terms_url):
        parsed = urlsplit(url)
        assert parsed.scheme == "https", url
        assert parsed.hostname, url
    # A source may publish reuse terms without an SPDX identifier.
    if source.licence is not None:
        assert source.licence.strip()
    assert source.expected_interval_hours > 0
    assert isinstance(dataset.observations_enabled, bool)
    if dataset.observations_enabled:
        assert dataset.supports_observations


@pytest.mark.parametrize("code", sorted(DATASETS))
def test_area(code: str) -> None:
    """Require a reviewed geographic extent and the matching municipality scheme."""
    dataset = DATASETS[code]
    source = dataset.description
    scheme, pattern = {
        "DE": ("de-ags", r"[0-9]{8}"),
        "BE": ("be-ins", r"[0-9]{5}"),
        "NL": ("nl-cbs", r"GM[0-9]{4}"),
    }[source.country]
    assert source.municipality_scheme == scheme
    assert re.fullmatch(pattern, source.municipality_code)
    assert re.fullmatch(rf"{source.country}-[A-Z0-9]+", source.subdivision)
    west, south, east, north = source.bounds
    assert -180 <= west < east <= 180
    assert -90 <= south < north <= 90
    if issubclass(dataset.source, MobidromCatalog):
        assert dataset.source.selection.feed.value == source.source_url
        assert dataset.source.selection.bounds == source.bounds


@pytest.mark.parametrize(
    "code", sorted(c for c, d in DATASETS.items() if d.enabled_for("catalog"))
)
def test_catalog_delivery(offline_dataset: Dataset, tmp_path: Path) -> None:
    """Deliver each active catalog through the pending file to mock storage."""
    client = MagicMock()
    code = offline_dataset.code
    key = run_once(client, "test", tmp_path, code)
    client.put_object.assert_called_once()
    body = client.put_object.call_args.kwargs["Body"]
    assert body == (tmp_path / code / "last.json").read_bytes()
    payload = json.loads(body)
    assert key == f"offstreet/{code}/{payload['delivery_id']}.json"
    assert payload["dataset"] == code
    assert payload["format"] == "nipkaart-offstreet-catalog-3"
    assert payload["source_count"] == len(payload["records"]) > 0


def invalid_record(complete: Collection) -> Collection:
    """Corrupt the last record so checking only the first will not suffice."""
    *rows, last = complete.records
    change = {"available": -1} if "available" in last else {"name": ""}
    return replace(complete, records=[*rows, last | change])


@pytest.mark.parametrize(
    ("code", "method"),
    [
        (code, method)
        for code, dataset in sorted(DATASETS.items())
        for method in ("collect", "observe")
        if method == "collect" or dataset.supports_observations
    ],
)
@pytest.mark.parametrize(
    "corrupt",
    [
        pytest.param(lambda _: SourceError("offline"), id="unavailable"),
        pytest.param(lambda c: replace(c, complete=False), id="incomplete"),
        pytest.param(lambda c: replace(c, pages_fetched=0), id="no-pages"),
        pytest.param(lambda c: replace(c, records=[], total_count=0), id="empty"),
        pytest.param(
            lambda c: replace(c, total_count=c.total_count + 1), id="count-mismatch"
        ),
        pytest.param(
            lambda c: replace(c, records=c.records * 2, total_count=c.total_count * 2),
            id="duplicate-id",
        ),
        pytest.param(invalid_record, id="invalid-record"),
    ],
)
def test_preserve_last_export(
    offline_dataset: Dataset,
    method: str,
    corrupt: Callable[[Collection], Collection | SourceError],
    tmp_path: Path,
) -> None:
    """Reject each failure independently, preserving the previous valid bytes."""
    output = tmp_path / "last.json"
    export = export_dataset if method == "collect" else export_observations
    code = offline_dataset.code
    asyncio.run(export(code, output))
    previous = output.read_bytes()
    source = offline_dataset.source
    complete = asyncio.run(getattr(source(), method)())
    failure = corrupt(complete)
    error = SourceError if isinstance(failure, SourceError) else ValueError
    with patch.object(source, method, side_effect=[failure]), pytest.raises(error):
        asyncio.run(export(code, output))
    assert output.read_bytes() == previous


@pytest.mark.parametrize(
    "code",
    [code for code, dataset in DATASETS.items() if dataset.enabled_for("observations")],
)
def test_invalid_observation_never_uploaded(offline_dataset: Dataset) -> None:
    """A broken adapter cannot upload an invalid general free count."""
    client = MagicMock()
    source = offline_dataset.source
    complete = asyncio.run(source().observe())
    invalid = invalid_record(complete)
    with (
        patch.object(source, "observe", return_value=invalid),
        pytest.raises(ValueError, match="available"),
    ):
        deliver_observations(client, "test", offline_dataset.code)
    client.put_object.assert_not_called()
