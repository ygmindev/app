import asyncio
from datetime import date
from pathlib import Path
from typing import Any

import httpx
import pytest
from lib_quant.datetime.models.period.period import Period
from lib_quant.fixed_income.models.credit.usd.us_treasury.us_treasury import USTreasury
from lib_quant.fixed_income.models.credit.usd.us_treasury_bill.us_treasury_bill import (
    USTreasuryBill,
)
from lib_quant.market import (
    DocumentDistiller,
    ExtractionTier,
    FinancialParser,
    HttpTransport,
    HybridExtractor,
    LlmExtractor,
    MarketDataCollectionAgent,
    MarketSource,
    PayloadFormat,
    RawPayload,
    RuleCache,
    SofrRateType,
    SwapMarketSpec,
    SwapRateRecord,
    TransportStatus,
    TreasuryMarketCollector,
    TreasuryMarketSpec,
    TreasuryRateRecord,
    TreasurySecurityType,
)

from ._helpers import MockTransport, html_payload


def test_financial_parser_prices_rates_tenors_and_dates() -> None:
    assert FinancialParser.parse_price("99-16") == 99.5
    assert FinancialParser.parse_price("99-16+") == 99.5 + 0.5 / 32.0
    assert FinancialParser.parse_price("99'165") == 99.5 + 0.5 / 32.0
    assert FinancialParser.parse_price("99 8/32") == 99.25
    assert FinancialParser.parse_price("+0.80%") is None
    assert FinancialParser.parse_price(True) is None

    assert FinancialParser.parse_rate("4.23%") == 0.0423
    assert FinancialParser.parse_rate("4.625") == 0.04625
    assert FinancialParser.parse_rate(0.045) == 0.045
    assert FinancialParser.parse_rate("425 bps") == 0.0425
    assert FinancialParser.parse_rate("4 5/8%") == 0.04625
    assert FinancialParser.parse_rate(float("nan")) is None

    assert FinancialParser.parse_tenor("3 Month") == "3M"
    assert FinancialParser.parse_tenor("26 Weeks") == "6M"
    assert FinancialParser.parse_tenor("TMUBMUSD10Y") == "10Y"
    assert FinancialParser.parse_tenor("BC_30YEAR") == "30Y"
    assert FinancialParser.as_tenor_label(Period(years=1)) == "1Y"
    assert FinancialParser.as_tenor_label("O/N") == "1D"
    with pytest.raises(ValueError):
        FinancialParser.as_tenor_label("not-a-tenor")

    assert FinancialParser.parse_sofr_rate_type("SOFR") == SofrRateType.OVERNIGHT
    assert FinancialParser.parse_sofr_rate_type("average30day") == SofrRateType.AVG_30D
    assert FinancialParser.parse_sofr_rate_type("SOFR Index") is None
    assert FinancialParser.parse_sofr_rate_type("3M Term SOFR") == SofrRateType.TERM_3M

    assert FinancialParser.parse_date("Yield to Maturity as of 11/20/2026") == date(2026, 11, 20)
    assert FinancialParser.parse_date("2026-11-20T17:05:00.000-0500") == date(2026, 11, 20)
    assert FinancialParser.parse_date("5:05 PM EST") is None


def test_treasury_record_pricing_and_spec_validation() -> None:
    as_of = date(2026, 11, 20)
    note = TreasuryRateRecord(
        record_key="10Y",
        tenor="10Y",
        security_type=TreasurySecurityType.NOTE,
        yield_rate=0.0492,
        coupon=0.05,
        maturity_date=date(2036, 11, 15),
        as_of_date=as_of,
    )
    assert isinstance(note.to_instrument(), USTreasury)
    assert abs((note.implied_clean_price() or 0.0) - 100.62) < 0.02
    assert note.clone(coupon=None).implied_clean_price() is None

    bill = TreasuryRateRecord(
        record_key="3M",
        tenor="3M",
        security_type=TreasurySecurityType.BILL,
        yield_rate=0.0423,
        coupon=0.0,
        maturity_date=date(2027, 2, 18),
        as_of_date=as_of,
    )
    assert isinstance(bill.to_instrument(), USTreasuryBill)
    assert abs((bill.implied_clean_price() or 0.0) - 98.97) < 0.01

    spec = TreasuryMarketSpec(target_keys=["3M", "10Y"])
    tbill = spec.build_and_validate(
        {"tenor": "US3M", "yield_rate": "4.24%", "price": "4.14", "as_of_date": "2026-11-20"},
        source_name="cnbc",
        source_url="https://quote.cnbc.com",
    )
    assert tbill is not None and tbill.price is None
    assert any(i.code == "IMPLAUSIBLE_CLEAN_PRICE" for i in tbill.issues)

    undated = TreasuryRateRecord(record_key="10Y", tenor="10Y", yield_rate=0.04)
    assert not spec.is_record_usable(undated)
    assert spec.is_record_usable(undated.clone(as_of_date=as_of))
    assert not SwapMarketSpec(target_keys=["2Y"]).is_record_usable(
        SwapRateRecord(record_key="2Y", tenor="2Y", rate=0.04)
    )

    col = TreasuryMarketCollector(tenors=[Period(years=10), "3M", "9M"])
    assert [s.name for s in col.sources] == ["openbb", "fred", "derivative_logic"]
    fred = next(s for s in col.sources if s.name == "fred")
    assert [
        ep.static_hints["record_key"]
        for ep in fred.expand_endpoints(needed_keys=set(col.build_spec().target_keys))
    ] == ["3M", "10Y"]


def test_http_transport_and_distiller_fingerprint_and_shell() -> None:
    bodies = {
        "/ok": httpx.Response(200, text="<html><table><tr><td>3M</td></tr></table></html>"),
        "/blocked": httpx.Response(403, text="nope"),
        "/challenge": httpx.Response(200, text="<html>Just a moment...</html>"),
        "/empty": httpx.Response(200, text="  "),
        "/missing": httpx.Response(404, text="gone"),
    }
    transport = HttpTransport(
        http_transport=httpx.MockTransport(lambda r: bodies[r.url.path]),
        backoff_seconds=0.0,
    )
    for path, expected in (
        ("/ok", TransportStatus.SUCCESS),
        ("/blocked", TransportStatus.BLOCKED),
        ("/challenge", TransportStatus.BLOCKED),
        ("/empty", TransportStatus.EMPTY),
        ("/missing", TransportStatus.HTTP_ERROR),
    ):
        assert asyncio.run(transport.fetch(f"https://example.com{path}")).status == expected

    distiller = DocumentDistiller()
    tmpl = (
        "<html><body><table><thead><tr><th>Tenor</th><th>Yield as of {day}</th></tr></thead>"
        "<tbody><tr><td>10 Year</td><td>4.78%</td></tr></tbody></table></body></html>"
    )
    d1 = distiller.distill(
        html_payload("https://example.com/rates", tmpl.format(day="11/20/2026")).clone(
            detected_format=PayloadFormat.HTML
        )
    )
    d2 = distiller.distill(
        html_payload("https://example.com/rates", tmpl.format(day="11/23/2026")).clone(
            detected_format=PayloadFormat.HTML
        )
    )
    assert d1.layout_fingerprint == d2.layout_fingerprint
    assert (d1.context_date, d2.context_date) == (date(2026, 11, 20), date(2026, 11, 23))

    shell = distiller.distill(
        html_payload(
            "https://www.wsj.com/bonds",
            "<html><body><h3>Treasurys</h3><div>Loading...</div><div>Loading...</div></body></html>",
        ).clone(detected_format=PayloadFormat.HTML)
    )
    assert shell.is_unhydrated_shell is True


def test_hybrid_extractor_caching_and_llm_grounding(tmp_path: Path) -> None:
    async def _run() -> None:
        spec = TreasuryMarketSpec(target_keys=["2Y", "10Y"])
        distiller = DocumentDistiller()
        cache_file = tmp_path / "rules.json"
        llm_calls = 0

        async def mock_llm(system_prompt: str, user_prompt: str) -> dict[str, Any]:
            nonlocal llm_calls
            llm_calls += 1
            return {
                "records": [
                    {
                        "tenor": "2Y",
                        "yield_rate": "4.63%",
                        "price": "99.99",
                        "as_of_date": "11/20/2026",
                        "raw_evidence": "Benchmark 2-Yr Note trading at 99.99 (4.63% YTM)",
                    },
                    {
                        "tenor": "10Y",
                        "yield_rate": "9.99%",
                        "raw_evidence": "fabricated 10Y quote",
                    },
                ]
            }

        extractor = HybridExtractor(
            rule_cache=RuleCache(storage_path=cache_file),
            llm_extractor=LlmExtractor(prompt_runner=mock_llm),
        )
        prose_doc = distiller.distill(
            html_payload(
                "https://desk.example.com/note",
                "<html><body><h2>Desk as of 11/20/2026</h2>"
                "<p>Benchmark 2-Yr Note trading at 99.99 (4.63% YTM).</p></body></html>",
            ).clone(detected_format=PayloadFormat.HTML),
            signal_keywords=spec.signal_keywords,
        )
        res_prose = await extractor.extract(prose_doc, spec, source_name="desk")
        assert llm_calls == 1 and len(res_prose.records) == 1
        assert res_prose.records[0].tenor == "2Y"
        assert any(i.code == "LLM_UNGROUNDED_RECORD" for i in res_prose.issues)

        tbl_doc = distiller.distill(
            html_payload(
                "https://rates.example.com/table",
                "<html><body><table><thead><tr><th>Tenor</th>"
                "<th>Yield to Maturity as of 11/20/2026</th><th>Price</th></tr></thead>"
                "<tbody><tr><td>2 Year</td><td>4.63%</td><td>99.99</td></tr>"
                "<tr><td>10 Year</td><td>4.78%</td><td>97.82</td></tr>"
                "</tbody></table></body></html>",
            ).clone(detected_format=PayloadFormat.HTML),
            signal_keywords=spec.signal_keywords,
        )
        assert (
            await extractor.extract(tbl_doc, spec, source_name="tbl")
        ).tier == ExtractionTier.DETERMINISTIC_TABLE
        extractor2 = HybridExtractor(rule_cache=RuleCache(storage_path=cache_file))
        res2 = await extractor2.extract(tbl_doc, spec, source_name="tbl")
        assert res2.tier == ExtractionTier.CACHED_RULE and len(res2.records) == 2

    asyncio.run(_run())


def test_agent_waterfall_merging_and_circuit_breaker() -> None:
    async def _run() -> None:
        xml = (
            '<?xml version="1.0" encoding="utf-8"?>'
            '<feed xmlns:m="http://schemas.microsoft.com/ado/2007/08/dataservices/metadata"'
            ' xmlns:d="http://schemas.microsoft.com/ado/2007/08/dataservices">'
            "<entry><content><m:properties><d:NEW_DATE>2026-11-20T00:00:00</d:NEW_DATE>"
            "<d:BC_3MONTH>4.23</d:BC_3MONTH><d:BC_10YEAR>4.78</d:BC_10YEAR>"
            "</m:properties></content></entry></feed>"
        )
        fminvest = (
            "<html><body><table><thead><tr><th>Tenor</th><th>Coupon</th><th>Maturity</th>"
            "<th>Yield to Maturity as of 11/20/2026</th><th>Price</th></tr></thead><tbody>"
            "<tr><td>3 Month</td><td>0.000</td><td>02/18/2027</td><td>4.23%</td><td>98.97</td></tr>"
            "<tr><td>10 Year</td><td>4.500</td><td>11/15/2036</td><td>5.10%</td><td>95.40</td></tr>"
            "</tbody></table></body></html>"
        )
        transport = MockTransport(
            responses={
                "https://www.marketwatch.com/investing/bond/tmubmusd03m": RawPayload(
                    url="https://www.marketwatch.com/investing/bond/tmubmusd03m",
                    status=TransportStatus.BLOCKED,
                    http_status=401,
                ),
                "https://www.wsj.com/bonds": html_payload(
                    "https://www.wsj.com/bonds",
                    "<html><body><p>Loading...</p><p>Loading...</p></body></html>",
                ),
                "https://home.treasury.gov/xml": RawPayload(
                    url="https://home.treasury.gov/xml",
                    status=TransportStatus.SUCCESS,
                    http_status=200,
                    content_type="text/xml",
                    text=xml,
                ),
                "https://www.fminvest.com/rates": html_payload(
                    "https://www.fminvest.com/rates", fminvest
                ),
                "https://backup.example.com/unused": html_payload(
                    "https://backup.example.com/unused", "{}"
                ),
            }
        )
        agent = MarketDataCollectionAgent(
            spec=TreasuryMarketSpec(
                target_keys=["3M", "10Y"],
                desired_fields=("yield_rate", "price", "coupon", "maturity_date", "as_of_date"),
            ),
            transport=transport,
            sources=[
                MarketSource(
                    name="marketwatch",
                    url_template="https://www.marketwatch.com/investing/bond/{symbol}",
                    symbol_by_key={"3M": "tmubmusd03m", "10Y": "tmubmusd10y"},
                ),
                MarketSource(name="wsj", url="https://www.wsj.com/bonds"),
                MarketSource(
                    name="treasury_xml",
                    url="https://home.treasury.gov/xml",
                    format_hint=PayloadFormat.XML,
                ),
                MarketSource(
                    name="fminvest",
                    url="https://www.fminvest.com/rates",
                    format_hint=PayloadFormat.HTML,
                ),
                MarketSource(name="unused", url="https://backup.example.com/unused"),
            ],
        )
        result = await agent.collect()
        assert result.is_fully_complete and result.coverage_ratio == 1.0
        assert "https://www.marketwatch.com/investing/bond/tmubmusd10y" not in transport.call_log
        assert "https://backup.example.com/unused" not in transport.call_log

        rec_10y = result.get(Period(years=10))
        assert rec_10y is not None
        assert (rec_10y.yield_rate, rec_10y.price, rec_10y.coupon) == (0.0478, 95.40, 0.045)
        assert rec_10y.field_provenance["yield_rate"].source_name == "treasury_xml"
        assert rec_10y.field_provenance["price"].source_name == "fminvest"
        assert any(i.code == "CROSS_SOURCE_DISCREPANCY" for i in result.cross_source_issues)
        assert len(result.to_db_records()) == 2 and len(result.df) == 2

    asyncio.run(_run())
