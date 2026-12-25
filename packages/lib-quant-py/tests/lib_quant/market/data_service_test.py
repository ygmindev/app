import asyncio
from datetime import date
from typing import Any
from unittest.mock import AsyncMock, patch

import pytest
from lib_ai.data.table_data import TableData
from lib_ai.data.time_series_data import TimeSeriesData
from lib_config.database.database import database_config
from lib_quant.market import (
    BaseDataService,
    MarketDataLoader,
    SofrMarketService,
    SwapMarketService,
    TableDataService,
    TimeSeriesDataService,
    TreasuryDataset,
    TreasuryMarketService,
)
from lib_shared.database.utils.database.database import Database


def test_base_requires_load() -> None:
    service: Any = BaseDataService
    with pytest.raises(TypeError, match="load"):
        service(dataset=TreasuryDataset())


@pytest.mark.parametrize("service", [TreasuryMarketService, SofrMarketService, SwapMarketService])
def test_market_services_are_time_series(service: type[BaseDataService[Any]]) -> None:
    assert issubclass(service, TimeSeriesDataService)


def test_load_returns_the_shape_of_the_service() -> None:
    table = TableData.from_dict({"record_key": ["2Y"]})
    series = TimeSeriesData.from_dict(
        {"as_of_date": [date(2026, 11, 19)], "yield_rate_2Y": [0.0476]}, time_column="as_of_date"
    )
    database = Database(
        config=database_config.clone(host="mongodb://localhost:27017", username=None, password=None)
    )
    with (
        patch.object(MarketDataLoader, "at", AsyncMock(return_value=table)) as at,
        patch.object(MarketDataLoader, "history", AsyncMock(return_value=series)) as history,
    ):
        tables = TableDataService(dataset=TreasuryDataset(), database=database)
        assert asyncio.run(tables.load(["2Y"], fields=["yield_rate"])) is table
        history.assert_not_called()

        treasury = TreasuryMarketService(database=database)
        assert asyncio.run(treasury.load(["2Y"], fields=["yield_rate"])) is series
        at.assert_called_once_with(["2Y"], fields=["yield_rate"], sources=None)
        history.assert_called_once_with(
            ["2Y"], fields=["yield_rate"], start=None, end=None, sources=None
        )
