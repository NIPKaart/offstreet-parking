"""Supply actual adapters with deterministic inputs at the upstream boundary."""

from contextlib import nullcontext
from datetime import datetime
from typing import TYPE_CHECKING
from unittest.mock import AsyncMock

import pytest
from hamburg import Collection as HamburgCollection
from odp_gent import Collection as GentCollection

from app.adapters.belgium import brussel, gent, liege
from app.adapters.germany import hamburg, muenster
from app.adapters.netherlands import amsterdam
from app.datasets import DATASETS
from app.providers.mobidrom import MobidromCatalog, read_snapshot
from tests.samples import (
    PUBLICATIONS,
    brussel_garage,
    garage,
    gent_facility,
    hamburg_facility,
    liege_garage,
    muenster_garage,
)

if TYPE_CHECKING:
    from mobidrom import ParkingFeed, ParkingPublication

    from app.datasets import Dataset


@pytest.fixture
def offline_dataset(code: str, monkeypatch: pytest.MonkeyPatch) -> Dataset:
    """Mock only the fetch, using the exact publication reviewed for each feed."""
    dataset = DATASETS[code]
    if dataset.source is amsterdam.Municipality:
        monkeypatch.setattr(
            amsterdam, "fetch_car_garages", AsyncMock(return_value=[garage()])
        )
    elif dataset.source is muenster.Municipality:
        monkeypatch.setattr(muenster, "request_slot", nullcontext)
        monkeypatch.setattr(
            muenster.StadtMuenster,
            "garages",
            AsyncMock(return_value=[muenster_garage()]),
        )
    elif dataset.source is brussel.Municipality:
        monkeypatch.setattr(brussel, "GARAGES", {"Ecuyer"})
        monkeypatch.setattr(brussel, "EXCLUDED", ("P+R HEYSEL",))
        monkeypatch.setattr(
            brussel.ODPBrussel,
            "all_garages",
            AsyncMock(return_value=[brussel_garage(), brussel_garage("P+R HEYSEL")]),
        )
    elif dataset.source is liege.Municipality:
        monkeypatch.setattr(liege, "GARAGES", {"Parking Cathédrale"})
        monkeypatch.setattr(liege, "EXCLUDED", ("P+R Bressoux",))
        monkeypatch.setattr(
            liege.ODPLiege,
            "all_garages",
            AsyncMock(return_value=[liege_garage(), liege_garage("P+R Bressoux")]),
        )
    elif dataset.source is gent.Municipality:
        rows = [
            gent_facility(),
            gent_facility(
                facility_id="https://stad.gent/parking/unknown",
                name="Unknown readings",
                free_space=None,
                total_capacity=None,
                updated_at=None,
                is_open=None,
                temporary_closed=None,
            ),
        ]
        result = GentCollection(rows, len(rows), 1, complete=True)
        monkeypatch.setattr(gent, "fetch_collection", AsyncMock(return_value=result))
    elif dataset.source is hamburg.Municipality:
        result = HamburgCollection([hamburg_facility()], 1, 1, complete=True)
        monkeypatch.setattr(hamburg, "fetch_collection", AsyncMock(return_value=result))
    elif issubclass(dataset.source, MobidromCatalog):
        mock_mobidrom(monkeypatch, code, dataset.source.selection.feed)
    else:
        pytest.fail(f"{code}: add an offline source fixture")
    return dataset


def mock_mobidrom(
    monkeypatch: pytest.MonkeyPatch, code: str, feed: ParkingFeed
) -> None:
    """Replay only the registered distribution."""
    path = PUBLICATIONS.get(feed)
    if path is None or not path.is_file():
        pytest.fail(f"{code}: missing reviewed publication for {feed}")
    publication = read_snapshot(path, feed, datetime.fromisoformat(path.stem))

    def replay(requested: ParkingFeed) -> ParkingPublication:
        if requested != feed:
            pytest.fail(f"{code}: requested {requested}, expected {feed}")
        return publication

    monkeypatch.setattr(
        "mobidrom.MOBIDROM.parking_collection", AsyncMock(side_effect=replay)
    )
