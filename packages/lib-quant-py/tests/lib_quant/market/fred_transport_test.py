import asyncio
import json
from datetime import date
from typing import Any

import pandas as pd

from lib_quant.market import (
    CompositeTransport,
    FredTransport,
    HttpTransport,
    MarketDataCollectionAgent,
    PayloadFormat,
    SofrMarketCollector,
    SofrRateType,
    TransportStatus,
    TreasuryMarketCollector,
)
from lib_quant.market.models.transport.fred_transport import FRED_URL_PREFIX

from ._helpers import MockTransport, json_payload


class _FakeFredTransport(FredTransport):
    series: dict[str, Any]

    def _load_series(self, series_id: str, key: str) -> pd.Series:
        return self.series[series_id]


def _fred_payload(series_id: str, day: str, value: float) -> Any:
    return json_payload(
        FRED_URL_PREFIX + series_id,
        {"series_id": series_id, "rate": value, "as_of_date": day},
    )


def test_fred_transport_fetch_and_errors(monkeypatch: Any) -> None:
    series = pd.Series(
        [4.61, float("nan")],
        index=pd.DatetimeIndex(["2026-11-18", "2026-11-19"]),
    )
    payload = asyncio.run(
        _FakeFredTransport(api_key="k", series={"DGS2": series}).fetch(
            FRED_URL_PREFIX + "DGS2"
        )
    )
    assert payload.status == TransportStatus.SUCCESS
    assert payload.detected_format == PayloadFormat.JSON
    assert json.loads(payload.text) == {
        "series_id": "DGS2",
        "rate": 4.61,
        "as_of_date": "2026-11-18",
    }

    monkeypatch.delenv("SERVER_FRED_API_KEY", raising=False)
    no_key = asyncio.run(FredTransport().fetch(FRED_URL_PREFIX + "DGS2"))
    assert (no_key.status, no_key.http_status) == (TransportStatus.HTTP_ERROR, 401)

    empty = _FakeFredTransport(
        api_key="k",
        series={"DGS2": pd.Series([float("nan")], index=pd.DatetimeIndex(["2026-11-19"]))},
    )
    assert (
        asyncio.run(empty.fetch(FRED_URL_PREFIX + "DGS2")).status
        == TransportStatus.EMPTY
    )


def test_composite_routes_fred_past_http() -> None:
    class _ExplodingHttp(HttpTransport):
        async def fetch(self, url: str, **kwargs: Any) -> Any:
            raise AssertionError(f"HTTP must not fetch {url}")

    fred = _FakeFredTransport(
        api_key="k",
        series={"DGS2": pd.Series([4.61], index=pd.DatetimeIndex(["2026-11-19"]))},
    )
    payload = asyncio.run(
        CompositeTransport(transports=[_ExplodingHttp(), fred]).fetch(
            FRED_URL_PREFIX + "DGS2"
        )
    )
    assert (payload.status, payload.transport_name) == (TransportStatus.SUCCESS, "fred")


def test_collectors_map_fred_series() -> None:
    async def _run() -> None:
        t_urls = {
            FRED_URL_PREFIX + "DGS2": _fred_payload("DGS2", "2026-11-19", 4.61),
            FRED_URL_PREFIX + "DGS10": _fred_payload("DGS10", "2026-11-19", 4.93),
        }
        t_transport = MockTransport(responses=t_urls)
        t_col = TreasuryMarketCollector(tenors=["2Y", "10Y"], transport=t_transport)
        t_res = await MarketDataCollectionAgent(
            spec=t_col.build_spec(),
            transport=t_transport,
            sources=[s for s in t_col.default_sources() if s.name == "fred"],
        ).collect()
        assert sorted(t_transport.call_log) == sorted(t_urls)
        assert {r.record_key: r.yield_rate for r in t_res.records} == {
            "2Y": 0.0461,
            "10Y": 0.0493,
        }
        assert all(r.as_of_date == date(2026, 11, 19) for r in t_res.records)

        s_urls = {
            FRED_URL_PREFIX + "SOFR": _fred_payload("SOFR", "2026-11-19", 3.91),
            FRED_URL_PREFIX + "SOFR30DAYAVG": _fred_payload(
                "SOFR30DAYAVG", "2026-11-19", 3.92
            ),
        }
        s_transport = MockTransport(responses=s_urls)
        s_col = SofrMarketCollector(
            rate_types=[SofrRateType.OVERNIGHT, SofrRateType.AVG_30D],
            transport=s_transport,
        )
        s_res = await MarketDataCollectionAgent(
            spec=s_col.build_spec(),
            transport=s_transport,
            sources=[s for s in s_col.default_sources() if s.name == "fred"],
        ).collect()
        assert {r.record_key: r.rate for r in s_res.records} == {
            "OVERNIGHT": 0.0391,
            "AVG_30D": 0.0392,
        }

    asyncio.run(_run())
