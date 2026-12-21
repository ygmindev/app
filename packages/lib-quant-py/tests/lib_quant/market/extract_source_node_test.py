import asyncio
from datetime import date
from typing import Any
from unittest.mock import patch

import httpx
import pytest
from lib_ai.model.llm.constants import LLM_PROVIDER
from lib_ai.model.llm.llm import Llm
from lib_quant.datetime.models.period.period import Period
from lib_quant.market import (
    CompositeTransport,
    DocumentDistiller,
    ExtractionTier,
    ExtractSourceNode,
    FinancialParser,
    FredTransport,
    HeuristicExtractor,
    HttpTransport,
    LlmExtractor,
    MarketRecord,
    MarketSource,
    PayloadFormat,
    RateField,
    RawPayload,
    SofrRateType,
    SwapMarketSpec,
    TransportStatus,
    TreasuryMarketService,
    TreasuryMarketSpec,
    TreasurySecurityType,
)
from lib_quant.market.models.extractor.llm_extractor import LlmExtractionOutput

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
    spec = TreasuryMarketSpec(target_keys=["3M", "10Y"])

    note = spec.build_and_validate(
        {
            "tenor": "10Y",
            "yield_rate": "4.92%",
            "price": "100.62",
            "coupon": "5.00%",
            "maturity_date": "2036-11-15",
            "as_of_date": "2026-11-20",
        },
        source_name="desk",
        source_url="https://desk.example.com",
    )
    assert note is not None and not note.issues
    assert note["security_type"] == TreasurySecurityType.NOTE

    mismatched_note = spec.build_and_validate(
        {
            "tenor": "10Y",
            "yield_rate": "4.92%",
            "price": "92.00",
            "coupon": "5.00%",
            "maturity_date": "2036-11-15",
            "as_of_date": "2026-11-20",
        },
        source_name="desk",
        source_url="https://desk.example.com",
    )
    assert mismatched_note is not None
    assert any(i.code == "PRICE_YIELD_MISMATCH" for i in mismatched_note.issues)

    tbill = spec.build_and_validate(
        {"tenor": "US3M", "yield_rate": "4.24%", "price": "4.14", "as_of_date": "2026-11-20"},
        source_name="cnbc",
        source_url="https://quote.cnbc.com",
    )
    assert tbill is not None and tbill["price"] is None
    assert any(i.code == "PRICE_OUT_OF_RANGE" for i in tbill.issues)

    undated = MarketRecord(record_key="10Y", values={"yield_rate": 0.04})
    assert not spec.is_record_valid(undated)
    assert spec.is_record_valid(undated.clone(as_of_date=as_of))
    assert (spec.key_field, spec.primary_field, spec.required_fields) == (
        "tenor",
        "yield_rate",
        ("yield_rate",),
    )
    assert next(iter(spec.field_synonyms)) == "tenor"
    assert not SwapMarketSpec(target_keys=["2Y"]).is_record_valid(
        MarketRecord(record_key="2Y", values={"rate": 0.04})
    )

    extended_spec = TreasuryMarketSpec(
        target_keys=["10Y"],
        fields=(*spec.fields, RateField(name="bid_yield", synonyms=("bid",))),
    )
    extended_rec = extended_spec.build_and_validate(
        {"tenor": "10Y", "yield_rate": "4.50%", "bid_yield": "4.49%", "as_of_date": "2026-11-20"},
        source_name="desk",
        source_url="https://desk.example.com",
    )
    assert extended_rec is not None and extended_rec["bid_yield"] == 0.0449
    assert "bid_yield" in extended_spec.stored_fields

    col = TreasuryMarketService(
        extractor=HeuristicExtractor(),
        spec=TreasuryMarketSpec(target_keys=[Period(years=10), "3M", "9M"]),
    )
    assert list(dict.fromkeys(s.name for s in col.sources)) == [
        "openbb",
        "fred",
        "derivative_logic",
    ]
    fred_keys = [FredTransport().record_key_for_url(s.url) for s in col.sources]
    assert [k for k in fred_keys if k in col.spec.target_keys] == ["3M", "10Y"]


def test_http_transport_and_distiller_fingerprint_and_shell() -> None:
    bodies = {
        "/ok": httpx.Response(200, text="<html><table><tr><td>3M</td></tr></table></html>"),
        "/shell": httpx.Response(200, text="<html><body><iframe src='/w'></iframe></body></html>"),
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
        ("/shell", TransportStatus.UNHYDRATED_SHELL),
        ("/blocked", TransportStatus.BLOCKED),
        ("/challenge", TransportStatus.BLOCKED),
        ("/empty", TransportStatus.EMPTY),
        ("/missing", TransportStatus.HTTP_ERROR),
    ):
        assert asyncio.run(transport.fetch(f"https://example.com{path}")).status == expected

    shell_url = "https://example.com/shell"
    fallback_browser = MockTransport(
        responses={
            shell_url: html_payload(shell_url, "<html><table><tr><td>3M</td></tr></table></html>")
        }
    )
    escalated = asyncio.run(
        CompositeTransport(transports=[transport, fallback_browser]).fetch(shell_url)
    )
    assert (escalated.status, escalated.transport_name) == (TransportStatus.SUCCESS, "mock")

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


def test_extractors_and_llm_grounding() -> None:
    async def _run() -> None:
        spec = TreasuryMarketSpec(target_keys=["2Y", "10Y"])
        distiller = DocumentDistiller()
        llm_calls = 0

        async def mock_llm(self: Any, system_prompt: str, user_prompt: str) -> LlmExtractionOutput:
            nonlocal llm_calls
            llm_calls += 1
            return LlmExtractionOutput.model_validate(
                {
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
            )

        llm_extractor = LlmExtractor(llm=Llm(secrets={LLM_PROVIDER.OPENROUTER: "test-key"}))
        with pytest.raises(ValueError, match="no credentials"):
            await LlmExtractor().extract(
                distiller.distill(
                    html_payload(
                        "https://x.example.com", "<html><body><p>x</p></body></html>"
                    ).clone(detected_format=PayloadFormat.HTML),
                ),
                spec,
                source_name="desk",
            )
        prose_doc = distiller.distill(
            html_payload(
                "https://desk.example.com/note",
                "<html><body><h2>Desk as of 11/20/2026</h2>"
                "<p>Benchmark 2-Yr Note trading at 99.99 (4.63% YTM).</p></body></html>",
            ).clone(detected_format=PayloadFormat.HTML),
            signal_keywords=spec.signal_keywords,
        )
        with patch.object(LlmExtractor, "_invoke", mock_llm):
            res_prose = await llm_extractor.extract(prose_doc, spec, source_name="desk")
        assert llm_calls == 1 and len(res_prose.records) == 1
        assert res_prose.records[0].record_key == "2Y"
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
        res_tbl = await HeuristicExtractor().extract(tbl_doc, spec, source_name="tbl")
        assert res_tbl.tier == ExtractionTier.DETERMINISTIC_TABLE and len(res_tbl.records) == 2

    asyncio.run(_run())


def test_collector_merges_sources_concurrently() -> None:
    xml_url, fm_url, mw_url = (
        "https://home.treasury.gov/xml",
        "https://www.fminvest.com/rates",
        "https://www.marketwatch.com/investing/bond/tmubmusd03m",
    )
    xml = (
        '<?xml version="1.0" encoding="utf-8"?>'
        '<feed xmlns:m="http://schemas.microsoft.com/ado/2007/08/dataservices/metadata"'
        ' xmlns:d="http://schemas.microsoft.com/ado/2007/08/dataservices">'
        "<entry><content><m:properties><d:NEW_DATE>2026-11-20T00:00:00</d:NEW_DATE>"
        "<d:BC_10YEAR>4.78</d:BC_10YEAR>"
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
            mw_url: RawPayload(url=mw_url, status=TransportStatus.BLOCKED, http_status=401),
            xml_url: RawPayload(
                url=xml_url,
                status=TransportStatus.SUCCESS,
                http_status=200,
                content_type="text/xml",
                text=xml,
            ),
            fm_url: html_payload(fm_url, fminvest),
        }
    )
    result = asyncio.run(
        ExtractSourceNode(
            spec=TreasuryMarketSpec(target_keys=["3M", "10Y"]),
            transport=transport,
            sources=[
                MarketSource(name="marketwatch", url=mw_url),
                MarketSource(name="treasury_xml", url=xml_url, format_hint=PayloadFormat.XML),
                MarketSource(name="fminvest", url=fm_url, format_hint=PayloadFormat.HTML),
            ],
        ).collect()
    )
    assert not result.missing_keys and not result.incomplete_keys
    assert result.attempts[0].transport_status == TransportStatus.BLOCKED

    rec_10y = result.get(Period(years=10))
    assert rec_10y is not None
    assert (rec_10y["yield_rate"], rec_10y["price"], rec_10y["coupon"]) == (0.0478, 95.40, 0.045)
    assert rec_10y.field_provenance["yield_rate"].source_name == "treasury_xml"
    assert rec_10y.field_provenance["price"].source_name == "fminvest"
    assert any(i.code == "CROSS_SOURCE_DISCREPANCY" for i in result.cross_source_issues)
