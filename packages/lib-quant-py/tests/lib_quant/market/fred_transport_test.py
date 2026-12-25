import asyncio
import json
from datetime import date
from typing import Any

import pandas as pd
from lib_quant.market import (
    CompositeTransport,
    ExtractSourceNode,
    FredTransport,
    HeuristicExtractor,
    HttpTransport,
    PayloadFormat,
    SofrDataset,
    SofrMarketService,
    SofrRateType,
    TransportStatus,
    TreasuryDataset,
    TreasuryMarketService,
)
from lib_quant.market.models.transport.fred_transport import FRED_URL_PREFIX
from lib_shared.core.utils.field.field import Field


class _FakeFredTransport(FredTransport):
    series: dict[str, Any]
    call_log: list[str] = Field(default_factory=list)

    def _load_series(self, series_id: str, key: str) -> pd.Series:
        self.call_log.append(series_id)
        return self.series[series_id]


def test_fred_transport_fetch_and_errors(monkeypatch: Any) -> None:
    series = pd.Series(
        [4.61, float("nan")],
        index=pd.DatetimeIndex(["2026-11-18", "2026-11-19"]),
    )
    payload = asyncio.run(
        _FakeFredTransport(api_key="k", series={"DGS2": series}).fetch(FRED_URL_PREFIX + "DGS2")
    )
    assert payload.status == TransportStatus.SUCCESS
    assert payload.detected_format == PayloadFormat.JSON
    assert json.loads(payload.text) == {
        "series_id": "DGS2",
        "rate": 4.61,
        "as_of_date": "2026-11-18",
        "record_key": "2Y",
    }

    monkeypatch.delenv("SERVER_FRED_API_KEY", raising=False)
    no_key = asyncio.run(FredTransport().fetch(FRED_URL_PREFIX + "DGS2"))
    assert (no_key.status, no_key.http_status) == (TransportStatus.HTTP_ERROR, 401)

    empty = _FakeFredTransport(
        api_key="k",
        series={"DGS2": pd.Series([float("nan")], index=pd.DatetimeIndex(["2026-11-19"]))},
    )
    assert asyncio.run(empty.fetch(FRED_URL_PREFIX + "DGS2")).status == TransportStatus.EMPTY


def test_composite_routes_fred_past_http() -> None:
    class _ExplodingHttp(HttpTransport):
        async def fetch(self, url: str, **kwargs: Any) -> Any:
            raise AssertionError(f"HTTP must not fetch {url}")

    fred = _FakeFredTransport(
        api_key="k",
        series={"DGS2": pd.Series([4.61], index=pd.DatetimeIndex(["2026-11-19"]))},
    )
    payload = asyncio.run(
        CompositeTransport(transports=[_ExplodingHttp(), fred]).fetch(FRED_URL_PREFIX + "DGS2")
    )
    assert (payload.status, payload.transport_name) == (TransportStatus.SUCCESS, "fred")


def test_collectors_map_fred_series() -> None:
    idx = pd.DatetimeIndex(["2026-11-19"])
    cases = [
        (
            TreasuryMarketService,
            TreasuryDataset(target_keys=["2Y", "10Y"]),
            {"DGS2": 4.61, "DGS10": 4.93},
            {"2Y": 0.0461, "10Y": 0.0493},
        ),
        (
            SofrMarketService,
            SofrDataset(target_keys=[SofrRateType.OVERNIGHT, SofrRateType.AVG_30D]),
            {"SOFR": 3.91, "SOFR30DAYAVG": 3.92},
            {"OVERNIGHT": 0.0391, "AVG_30D": 0.0392},
        ),
    ]
    for service_cls, dataset, values, expected in cases:
        transport = _FakeFredTransport(
            api_key="k", series={sid: pd.Series([v], index=idx) for sid, v in values.items()}
        )
        service = service_cls(extractor=HeuristicExtractor(), dataset=dataset, transport=transport)
        result = asyncio.run(
            ExtractSourceNode(
                dataset=dataset,
                transport=transport,
                sources=[s for s in service.sources if s.name == "fred"],
            ).collect()
        )
        assert sorted(transport.call_log) == sorted(values)
        assert {r.record_key: r[dataset.primary_field] for r in result.records} == expected
        assert all(r.as_of_date == date(2026, 11, 19) for r in result.records)
