import asyncio
import json
from datetime import date, timedelta
from types import SimpleNamespace
from typing import Any

import pandas as pd

from lib_quant.market import (
    CompositeTransport,
    FinancialParser,
    HttpTransport,
    MarketDataCollectionAgent,
    MarketSource,
    OpenBBTransport,
    PayloadFormat,
    SofrMarketCollector,
    SwapMarketCollector,
    TransportStatus,
    TreasuryMarketCollector,
)
from lib_quant.market.models.transport.openbb_transport import OPENBB_URL_PREFIX

from ._helpers import MockTransport, json_payload

TREASURY_URL = OPENBB_URL_PREFIX + (
    "fixedincome.government.treasury_rates?provider=federal_reserve&latest=1"
)


class _Command:
    def __init__(self, frame: pd.DataFrame) -> None:
        self.frame = frame
        self.calls: list[dict[str, Any]] = []

    def __call__(self, provider: str, start_date: str | None = None) -> Any:
        self.calls.append({"provider": provider, "start_date": start_date})
        return SimpleNamespace(to_df=lambda: self.frame)


class _FakeOpenBB(OpenBBTransport):
    obb: Any

    def _load_obb(self) -> Any:
        return self.obb


def _ns(path: str, command: Any) -> SimpleNamespace:
    root = SimpleNamespace()
    node = root
    parts = path.split(".")
    for part in parts[:-1]:
        child = SimpleNamespace()
        setattr(node, part, child)
        node = child
    setattr(node, parts[-1], command)
    return root


def _treasury_frame() -> pd.DataFrame:
    return pd.DataFrame(
        {"month_3": [0.0431, 0.0434], "year_2": [0.0472, 0.0476], "year_10": [0.0501, 0.0504]},
        index=pd.Index([date(2026, 11, 18), date(2026, 11, 19)], name="date"),
    )


def test_unit_first_tenor_labels() -> None:
    assert {
        raw: FinancialParser.parse_tenor(raw)
        for raw in ("month_3", "year_10", "year 5", "Month-6", "week_52")
    } == {"month_3": "3M", "year_10": "10Y", "year 5": "5Y", "Month-6": "6M", "week_52": "1Y"}
    for raw in ("Y2", "W4", "Mon 20", "date", "maturity_years"):
        assert FinancialParser.parse_tenor(raw) is None


def test_openbb_transport_fetch_nan_empty_and_errors() -> None:
    cmd = _Command(_treasury_frame())
    transport = _FakeOpenBB(obb=_ns("fixedincome.government.treasury_rates", cmd))
    payload = asyncio.run(transport.fetch(TREASURY_URL))
    assert payload.status == TransportStatus.SUCCESS
    assert cmd.calls == [
        {
            "provider": "federal_reserve",
            "start_date": (date.today() - timedelta(days=14)).isoformat(),
        }
    ]
    assert json.loads(payload.text) == [
        {"date": "2026-11-19", "month_3": 0.0434, "year_2": 0.0476, "year_10": 0.0504}
    ]

    sofr_frame = pd.DataFrame(
        {"rate": [0.0391], "volume": [float("nan")]},
        index=pd.Index([date(2026, 11, 19)], name="date"),
    )
    sofr_url = OPENBB_URL_PREFIX + "fixedincome.rate.sofr?provider=federal_reserve"
    sofr_t = _FakeOpenBB(obb=_ns("fixedincome.rate.sofr", _Command(sofr_frame)))
    assert json.loads(asyncio.run(sofr_t.fetch(sofr_url)).text) == [
        {"date": "2026-11-19", "rate": 0.0391, "volume": None}
    ]

    empty_t = _FakeOpenBB(obb=_ns("fixedincome.rate.sofr", _Command(sofr_frame.iloc[0:0])))
    assert asyncio.run(empty_t.fetch(sofr_url)).status == TransportStatus.EMPTY

    for bad in ("fixedincome.nope", "__class__.__mro__", "fixedincome..sofr"):
        assert (
            asyncio.run(sofr_t.fetch(f"{OPENBB_URL_PREFIX}{bad}?provider=x")).status
            == TransportStatus.NETWORK_ERROR
        )

    unnamed = pd.DataFrame({"index": ["SOFR"], "tenor": ["2Y"], "rate": [4.545]})
    ois_t = _FakeOpenBB(obb=_ns("cftc.ois_curve", _Command(unnamed)))
    assert json.loads(
        asyncio.run(ois_t.fetch(OPENBB_URL_PREFIX + "cftc.ois_curve?provider=cftc")).text
    ) == [{"index": "SOFR", "tenor": "2Y", "rate": 4.545}]


def test_composite_routes_openbb_past_http() -> None:
    class _ExplodingHttp(HttpTransport):
        async def fetch(self, url: str, **kwargs: Any) -> Any:
            raise AssertionError(f"HTTP must not fetch {url}")

    openbb = _FakeOpenBB(
        obb=_ns("fixedincome.government.treasury_rates", _Command(_treasury_frame()))
    )
    payload = asyncio.run(
        CompositeTransport(transports=[_ExplodingHttp(), openbb]).fetch(TREASURY_URL)
    )
    assert (payload.status, payload.transport_name) == (TransportStatus.SUCCESS, "openbb")


def test_collectors_read_openbb_curves() -> None:
    async def _run() -> None:
        t_obb = _FakeOpenBB(
            obb=_ns("fixedincome.government.treasury_rates", _Command(_treasury_frame()))
        )
        t_col = TreasuryMarketCollector(tenors=["3M", "2Y", "10Y"], transport=t_obb)
        t_res = await MarketDataCollectionAgent(
            spec=t_col.build_spec(),
            transport=t_obb,
            sources=[s for s in t_col.default_sources() if s.name == "openbb"],
        ).collect()
        assert {r.record_key: r.yield_rate for r in t_res.records} == {
            "3M": 0.0434,
            "2Y": 0.0476,
            "10Y": 0.0504,
        }

        s_frame = pd.DataFrame(
            {"rate": [0.0391]},
            index=pd.Index([date(2026, 11, 19)], name="date"),
        )
        s_obb = _FakeOpenBB(obb=_ns("fixedincome.rate.sofr", _Command(s_frame)))
        s_col = SofrMarketCollector(rate_types=["OVERNIGHT"], transport=s_obb)
        s_res = await MarketDataCollectionAgent(
            spec=s_col.build_spec(),
            transport=s_obb,
            sources=[s for s in s_col.default_sources() if s.name == "openbb"],
        ).collect()
        assert s_res.records[0].rate == 0.0391

        ois_frame = pd.DataFrame(
            {
                "date": [date(2026, 11, 20)] * 2,
                "as_of_date": [date(2026, 11, 20), date(2026, 11, 19)],
                "tenor": ["2Y", "10Y"],
                "rate": [4.545, 4.58],
            }
        )
        ois_obb = _FakeOpenBB(obb=_ns("cftc.ois_curve", _Command(ois_frame)))
        ois_col = SwapMarketCollector(tenors=["2Y", "10Y"], transport=ois_obb)
        ois_res = await MarketDataCollectionAgent(
            spec=ois_col.build_spec(),
            transport=ois_obb,
            sources=[s for s in ois_col.default_sources() if s.name == "openbb"],
        ).collect()
        assert {r.record_key: r.rate for r in ois_res.records} == {
            "2Y": 0.04545,
            "10Y": 0.0458,
        }

    asyncio.run(_run())


def test_cross_source_freshness_merging_and_fallback() -> None:
    vendor_url = "https://vendor.example/treasuries.json"
    sources = [
        MarketSource(name="openbb", url=TREASURY_URL, format_hint=PayloadFormat.JSON),
        MarketSource(name="vendor", url=vendor_url, format_hint=PayloadFormat.JSON),
    ]

    def _run(openbb_day: str | None, vendor_day: str) -> Any:
        responses = {
            vendor_url: json_payload(
                vendor_url,
                [
                    {
                        "tenor": "2Y",
                        "yield": "4.63",
                        "price": "99.99",
                        "coupon": "4.625",
                        "as_of_date": vendor_day,
                    }
                ],
            )
        }
        if openbb_day is not None:
            responses[TREASURY_URL] = json_payload(
                TREASURY_URL, [{"date": openbb_day, "year_2": 0.0476}]
            )
        agent = MarketDataCollectionAgent(
            spec=TreasuryMarketCollector(tenors=["2Y"]).build_spec(),
            transport=MockTransport(responses=responses),
            sources=sources,
            stop_when_complete=False,
        )
        return asyncio.run(agent.collect())

    fresher = _run("2026-11-19", "2026-11-20").records[0]
    assert (fresher.primary_source, fresher.yield_rate, fresher.price) == (
        "vendor",
        0.0463,
        99.99,
    )

    older = _run("2026-11-20", "2026-11-19").records[0]
    assert (older.primary_source, older.yield_rate, older.price, older.coupon) == (
        "openbb",
        0.0476,
        None,
        0.04625,
    )

    same_day = _run("2026-11-20", "2026-11-20").records[0]
    assert (same_day.primary_source, same_day.yield_rate, same_day.price) == (
        "openbb",
        0.0476,
        99.99,
    )

    fallback = _run(None, "2026-11-20")
    assert [a.transport_status for a in fallback.attempts] == [
        TransportStatus.NETWORK_ERROR,
        TransportStatus.SUCCESS,
    ]
    assert fallback.records[0].primary_source == "vendor"
