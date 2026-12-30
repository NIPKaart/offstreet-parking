"""Enforce shared registry and export guarantees for every registered dataset."""

import asyncio
import re
import socket
from dataclasses import replace
from typing import TYPE_CHECKING
from unittest.mock import patch
from urllib.parse import urlsplit

import pytest
from pytest_socket import SocketBlockedError

from app.datasets import DATASETS
from app.export import export_dataset
from app.observations import export_observations
from app.providers.mobidrom import MobidromCatalog
from app.records import SourceError
from tests.offline import offline_source

if TYPE_CHECKING:
    from pathlib import Path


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
    """Check source attribution, area identifiers and opt-in delivery policy."""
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
    if source.licence is None:
        assert code == "be-gent-parking"
        assert "Modellicentie Gratis Hergebruik" in source.attribution
    else:
        assert source.licence.strip()
    assert source.expected_interval_hours > 0
    assert isinstance(dataset.catalog_enabled, bool)
    assert isinstance(dataset.observations_enabled, bool)
    if dataset.observations_enabled:
        assert dataset.catalog_enabled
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
    ("code", "method"),
    [
        (code, method)
        for code, dataset in sorted(DATASETS.items())
        for method in ("collect", "observe")
        if method == "collect" or dataset.supports_observations
    ],
)
def test_preserve_last_export(code: str, method: str, tmp_path: Path) -> None:
    """Never replace a previous export after a failed or incomplete retrieval."""
    output = tmp_path / "last.json"
    export = export_dataset if method == "collect" else export_observations
    source = DATASETS[code].source
    with offline_source(code):
        complete = asyncio.run(getattr(source(), method)())
    failures = [
        SourceError("offline"),
        replace(complete, complete=False),
        replace(complete, pages_fetched=0),
        replace(complete, records=[], total_count=0),
        replace(complete, total_count=complete.total_count + 1),
        replace(
            complete, records=complete.records * 2, total_count=complete.total_count * 2
        ),
    ]
    with patch.object(source, method, side_effect=[complete, *failures]):
        asyncio.run(export(code, output))
        previous = output.read_bytes()
        for failure in failures:
            error = SourceError if isinstance(failure, SourceError) else ValueError
            with pytest.raises(error):
                asyncio.run(export(code, output))
            assert output.read_bytes() == previous
