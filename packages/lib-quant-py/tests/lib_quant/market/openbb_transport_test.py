import asyncio
import json
from datetime import date, timedelta
from types import SimpleNamespace
from typing import Any

import pandas as pd
import pytest
from lib_quant.market import (
    CompositeTransport,
    Endpoint,
    ExtractSourceNode,
    HttpTransport,
    MarketSource,
    OpenBBTransport,
    PayloadFormat,
    SofrDataset,
    SwapDataset,
    TransportStatus,
    TreasuryDataset,
)
from lib_quant.market.models.transport.openbb_transport import OPENBB_URL_PREFIX
from lib_quant.market.utils.market_service import (
    OPENBB_OIS_URL,
    OPENBB_SOFR_URL,
    OPENBB_TREASURY_URL,
)

from ._helpers import MockTransport, json_payload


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


@pytest.mark.parametrize(
    ("raw", "label"),
    [
        ("month_3", "3M"),
        ("year_10", "10Y"),
        ("year 5", "5Y"),
        ("Month-6", "6M"),
        ("week_52", "1Y"),
        ("3 Month", "3M"),
        ("26 Weeks", "6M"),
        ("O/N", "1D"),
        ("TMUBMUSD10Y", "10Y"),
        ("BC_30YEAR", "30Y"),
        ("1.5Y", "18M"),
        ("1.5 Year Note", "18M"),
        ("Y2", None),
        ("W4", None),
        ("Mon 20", None),
        ("date", None),
        ("maturity_years", None),
    ],
)
def test_tenor_labels(raw: str, label: str | None) -> None:
    assert TreasuryDataset().normalize_key(raw) == label


def test_openbb_transport_fetch_nan_empty_and_errors() -> None:
    cmd = _Command(_treasury_frame())
    transport = _FakeOpenBB(obb=_ns("fixedincome.government.treasury_rates", cmd))
    payload = asyncio.run(transport.fetch(OPENBB_TREASURY_URL))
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
        {
            "date": "2026-11-19",
            "rate": 0.0391,
            "volume": None,
            "rate_type": "OVERNIGHT",
            "record_key": "OVERNIGHT",
        }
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
        CompositeTransport(transports=[_ExplodingHttp(), openbb]).fetch(OPENBB_TREASURY_URL)
    )
    assert (payload.status, payload.transport_name) == (TransportStatus.SUCCESS, "openbb")


def test_collectors_read_openbb_curves() -> None:
    sofr_frame = pd.DataFrame({"rate": [0.0391]}, index=pd.Index([date(2026, 11, 19)], name="date"))
    ois_frame = pd.DataFrame(
        {
            "date": [date(2026, 11, 20)] * 2,
            "as_of_date": [date(2026, 11, 20), date(2026, 11, 19)],
            "tenor": ["2Y", "10Y"],
            "rate": [4.545, 4.58],
        }
    )
    cases = [
        (
            TreasuryDataset(target_keys=["3M", "2Y", "10Y"]),
            OPENBB_TREASURY_URL,
            "fixedincome.government.treasury_rates",
            _treasury_frame(),
            {"3M": 0.0434, "2Y": 0.0476, "10Y": 0.0504},
        ),
        (
            SofrDataset(target_keys=["OVERNIGHT"]),
            OPENBB_SOFR_URL,
            "fixedincome.rate.sofr",
            sofr_frame,
            {"OVERNIGHT": 0.0391},
        ),
        (
            SwapDataset(target_keys=["2Y", "10Y"]),
            OPENBB_OIS_URL,
            "cftc.ois_curve",
            ois_frame,
            {"2Y": 0.04545, "10Y": 0.0458},
        ),
    ]
    for dataset, url, command, frame, expected in cases:
        result = asyncio.run(
            ExtractSourceNode(
                dataset=dataset,
                transport=_FakeOpenBB(obb=_ns(command, _Command(frame))),
                sources=[
                    MarketSource(
                        name="openbb", endpoints=[Endpoint(url=url, format_hint=PayloadFormat.JSON)]
                    )
                ],
            ).collect()
        )
        assert {r.record_key: r[dataset.primary_field] for r in result.records} == expected


def test_cross_source_freshness_merging_and_fallback() -> None:
    vendor_url = "https://vendor.example/treasuries.json"
    sources = [
        MarketSource(
            name="openbb",
            endpoints=[Endpoint(url=OPENBB_TREASURY_URL, format_hint=PayloadFormat.JSON)],
        ),
        MarketSource(
            name="vendor", endpoints=[Endpoint(url=vendor_url, format_hint=PayloadFormat.JSON)]
        ),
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
            responses[OPENBB_TREASURY_URL] = json_payload(
                OPENBB_TREASURY_URL, [{"date": openbb_day, "year_2": 0.0476}]
            )
        agent = ExtractSourceNode(
            dataset=TreasuryDataset(target_keys=["2Y"]),
            transport=MockTransport(responses=responses),
            sources=sources,
        )
        return asyncio.run(agent.collect())

    fresher = _run("2026-11-19", "2026-11-20").records[0]
    assert (fresher.primary_source, fresher["yield_rate"], fresher["price"]) == (
        "vendor",
        0.0463,
        99.99,
    )

    older = _run("2026-11-20", "2026-11-19").records[0]
    assert (older.primary_source, older["yield_rate"], older["price"], older["coupon"]) == (
        "openbb",
        0.0476,
        None,
        None,
    )

    same_day = _run("2026-11-20", "2026-11-20").records[0]
    assert (same_day.primary_source, same_day["yield_rate"], same_day["price"]) == (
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
