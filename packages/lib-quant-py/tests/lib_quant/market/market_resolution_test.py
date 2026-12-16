import asyncio
from datetime import date
from typing import Any

from lib_quant.market import (
    MarketDomain,
    MarketObservation,
    MarketResolver,
    MarketSourceName,
    ResolutionPolicy,
    SofrMarketSpec,
    TreasuryMarketCollector,
    TreasuryMarketSpec,
)
from lib_quant.market.models.collector.treasury_market_collector import (
    OPENBB_TREASURY_URL,
)

from ._helpers import MockTransport, json_payload


def _obs(
    source: MarketSourceName,
    key: str,
    field: str,
    value: float,
    day: str,
    *,
    domain: MarketDomain = MarketDomain.TREASURY,
) -> MarketObservation:
    return MarketObservation(
        run_id="run-1",
        domain=domain,
        record_key=key,
        as_of_date=date.fromisoformat(day),
        field_name=field,
        value=value,
        source=source,
        source_rank=list(MarketSourceName).index(source) + 1,
        source_url=f"test://{source.value}",
        raw_value=str(value),
    )


def _treasury_resolver(
    keys: list[str] = ["2Y"], **policy: Any
) -> MarketResolver:
    return MarketResolver(
        spec=TreasuryMarketSpec(target_keys=keys),
        policy=ResolutionPolicy(**policy),
    )


def test_latest_date_and_rank_resolution() -> None:
    obs = [
        _obs(MarketSourceName.OPENBB, "2Y", "yield_rate", 0.0476, "2026-11-19"),
        _obs(MarketSourceName.FRED, "2Y", "yield_rate", 0.0476, "2026-11-19"),
        _obs(MarketSourceName.DERIVATIVE_LOGIC, "2Y", "yield_rate", 0.0463, "2026-11-20"),
    ]
    resolved = _treasury_resolver().resolve(obs)
    (row,) = resolved.rows
    assert (row.source, row.as_of_date, row.value) == (
        "derivative_logic",
        date(2026, 11, 20),
        0.0463,
    )
    assert row.has_as_of_mismatch and not row.has_discrepancy
    assert [a.source for a in row.alternatives] == ["openbb", "fred"]
    assert resolved.observations_df.set_index("source")["is_selected"].to_dict() == {
        "openbb": False,
        "fred": False,
        "derivative_logic": True,
    }
    assert resolved.records[0].yield_rate == 0.0463

    by_rank = _treasury_resolver(prefer_latest_as_of=False).resolve(obs)
    assert by_rank.rows[0].source == "openbb"

    with_missing = _treasury_resolver(keys=["2Y", "10Y"]).resolve(obs)
    assert with_missing.missing_keys == ["10Y"] and not with_missing.is_fully_complete


def test_same_day_discrepancy_and_tolerance() -> None:
    obs = [
        _obs(MarketSourceName.OPENBB, "2Y", "yield_rate", 0.0476, "2026-11-20"),
        _obs(MarketSourceName.FRED, "2Y", "yield_rate", 0.0476, "2026-11-20"),
        _obs(MarketSourceName.DERIVATIVE_LOGIC, "2Y", "yield_rate", 0.0450, "2026-11-20"),
    ]
    resolved = _treasury_resolver().resolve(obs)
    (row,) = resolved.rows
    assert (row.source, row.has_discrepancy, row.n_agreeing) == ("openbb", True, 2)
    assert any(i.code == "CROSS_SOURCE_DISCREPANCY" for i in resolved.issues)

    lenient = _treasury_resolver(tolerances={"yield_rate": 0.01}).resolve(obs)
    assert not lenient.has_discrepancies and lenient.rows[0].n_agreeing == 3


def test_anchor_date_and_as_of_tolerance_window() -> None:
    openbb, dl = MarketSourceName.OPENBB, MarketSourceName.DERIVATIVE_LOGIC
    resolved = _treasury_resolver().resolve(
        [
            _obs(openbb, "2Y", "yield_rate", 0.0476, "2026-11-19"),
            _obs(openbb, "2Y", "price", 99.5, "2026-11-19"),
            _obs(dl, "2Y", "yield_rate", 0.0478, "2026-11-20"),
        ]
    )
    (rec,) = resolved.records
    assert (rec.yield_rate, rec.as_of_date, rec.price) == (
        0.0478,
        date(2026, 11, 20),
        None,
    )
    assert "FIELD_DATE_MISMATCH" in [i.code for i in resolved.issues]
    assert {"yield_rate", "price"} <= set(resolved.resolved_df.field_name)

    sofr_obs = [
        _obs(openbb, "OVERNIGHT", "rate", 0.0391, "2026-11-19", domain=MarketDomain.SOFR),
        _obs(dl, "OVERNIGHT", "rate", 0.0391, "2026-11-20", domain=MarketDomain.SOFR),
    ]
    sofr_res = MarketResolver(spec=SofrMarketSpec(target_keys=["OVERNIGHT"])).resolve(
        sofr_obs
    )
    assert sofr_res.records[0].primary_source == "openbb"
    strict = MarketResolver(
        spec=SofrMarketSpec(target_keys=["OVERNIGHT"]),
        policy=ResolutionPolicy(as_of_tolerance_days=0),
    ).resolve(sofr_obs)
    assert strict.records[0].primary_source == "derivative_logic"


def test_collection_survives_failures_and_flattens_observations() -> None:
    async def _run() -> None:
        transport = MockTransport(
            responses={
                OPENBB_TREASURY_URL: json_payload(
                    OPENBB_TREASURY_URL, [{"date": "2026-11-19", "year_2": 0.0476}]
                )
            },
            exploding=["thefinancials.com"],
        )
        collection = await TreasuryMarketCollector(
            tenors=["2Y"], transport=transport
        ).collect()
        by_source = {c.source: c for c in collection.sources}
        assert list(by_source) == ["openbb", "fred", "derivative_logic"]
        assert by_source["openbb"].n_records == 1
        assert "NETWORK_ERROR" in by_source["fred"].failure_summary
        assert by_source["derivative_logic"].error == "RuntimeError: transport blew up"

        (obs,) = collection.observations
        assert (obs.source, obs.record_key, obs.field_name, obs.value) == (
            "openbb",
            "2Y",
            "yield_rate",
            0.0476,
        )
        resolved = collection.resolve()
        assert resolved.get("2Y").yield_rate == 0.0476
        assert {
            i.field_name for i in resolved.issues if i.code == "SOURCE_UNAVAILABLE"
        } == {"fred", "derivative_logic"}

    asyncio.run(_run())
