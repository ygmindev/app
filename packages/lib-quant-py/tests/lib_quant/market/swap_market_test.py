import asyncio
from datetime import date

from lib_quant.curve.models.ois_curve.ois_curve import OisCurve
from lib_quant.datetime.models.calendar.calendar import Calendar
from lib_quant.datetime.models.period.period import Period
from lib_quant.market import (
    DocumentDistiller,
    ExtractionTier,
    FinancialParser,
    HybridExtractor,
    MarketDataCollectionAgent,
    MarketSource,
    PayloadFormat,
    RawPayload,
    ResolutionPolicy,
    RuleCache,
    SwapMarketCollector,
    SwapMarketSpec,
    SwapRateRecord,
    TreasuryMarketSpec,
)
from lib_quant.market.constants import DERIVATIVE_LOGIC_RATES_URL
from lib_quant.market.models.collector.swap_market_collector import OPENBB_OIS_URL

from ._helpers import MockTransport, html_payload, json_payload

CHATHAM_OIS_URL = (
    "https://cf.com/public-api/public-rates/AnnualSOFRCompoundSwapRates.json/"
)


def _row(label: str, *values: str) -> str:
    cells = "".join(
        f"<div class='widgetTableCell field{i + 2} col{i + 2}'>{v}</div>"
        for i, v in enumerate(values)
    )
    return (
        f"<div class='TableRow odd'><div class='widgetTableCell field1 col1'>"
        f"{label}</div>{cells}</div>"
    )


def _section(title: str, rows: list[str]) -> str:
    return (
        f"<div class='Section'><div class='sectionBreakRow sectionBreak'>{title}"
        f"</div>{''.join(rows)}</div>"
    )


def _widget_payload(
    day: str = "20-Nov-26",
    ois_2y: str = "4.52%",
    ois_10y: str = "4.54%",
) -> RawPayload:
    header = "".join(
        f"<div class='widgetTableCell header{i + 1}'>{h}</div>"
        for i, h in enumerate(["", day, "Yest", "Chg"])
    )
    markup = (
        "<html lang='en'><head><title>Interest Rate Market Update</title></head>"
        f"<body><div id='TableHeaderRow'>{header}</div>"
        + _section(
            "Short Term Rates",
            [
                _row("SOFR Overnight", "3.91%", "3.90%", "0.01%"),
                _row("3-month Term SOFR", "4.20%", "4.19%", "0.01%"),
            ],
        )
        + _section(
            "SOFR Swap Rates (1-Month)",
            [_row("1-Year", "4.41%", "4.47%", "-0.06%"), _row("2-Year", "4.42%", "4.51%", "-0.09%")],
        )
        + _section(
            "SOFR Swap Rates (Annual)",
            [_row("2-Year", ois_2y, "4.61%", "-0.10%"), _row("10-Year", ois_10y, "4.64%", "-0.10%")],
        )
        + _section(
            "Treasuries",
            [_row("2-Year Treasury", "4.63%", "4.78%", "-0.15%"), _row("30-Year Treasury", "5.31%", "5.40%", "-0.09%")],
        )
        + _section("Notable", [_row("30-Yr Fixed Rate Mtge.", "7.29%", "7.26%", "0.03%")])
        + "</body></html>"
    )
    escaped = markup.replace("<", "\\u003c").replace(">", "\\u003e").replace("'", "\\u0027")
    js = f'var div = document.createElement("span");\ndiv.innerHTML = "{escaped}";'
    return html_payload(DERIVATIVE_LOGIC_RATES_URL, js)


def _collector_transport(
    *, openbb_as_of: str = "2026-11-19", openbb_2y: float = 4.611, **widget_kwargs: str
) -> MockTransport:
    rows = [
        {"date": "2026-11-20", "index": "SOFR", "as_of_date": openbb_as_of, "tenor": tenor, "rate": rate}
        for tenor, rate in (("1Y", 4.574), ("2Y", openbb_2y), ("10Y", 4.641))
    ]
    return MockTransport(
        responses={
            DERIVATIVE_LOGIC_RATES_URL: _widget_payload(**widget_kwargs),
            OPENBB_OIS_URL: json_payload(OPENBB_OIS_URL, rows),
        }
    )


def test_strict_date_and_widget_section_filtering() -> None:
    assert FinancialParser.parse_strict_date("20-Nov-26") == date(2026, 11, 20)
    for bad in ("3M", "Mon", "May", "Yest", "4.52%"):
        assert FinancialParser.parse_strict_date(bad) is None
    assert FinancialParser.latest_dated_column(["", "20-Nov-26", "Yest"]) == (
        1,
        date(2026, 11, 20),
    )

    doc = DocumentDistiller().distill(
        _widget_payload().clone(detected_format=PayloadFormat.HTML)
    )
    tables = [b for b in doc.blocks if b.block_id.startswith("html_table")]
    assert [b.title for b in tables] == [
        "Short Term Rates",
        "SOFR Swap Rates (1-Month)",
        "SOFR Swap Rates (Annual)",
        "Treasuries",
        "Notable",
    ]

    async def _run() -> None:
        dl = [MarketSource(name="dl", url=DERIVATIVE_LOGIC_RATES_URL, format_hint=PayloadFormat.HTML)]
        transport = MockTransport(responses={DERIVATIVE_LOGIC_RATES_URL: _widget_payload()})

        swaps = await MarketDataCollectionAgent(
            spec=SwapMarketSpec(target_keys=["1Y", "2Y", "10Y"]),
            transport=transport,
            sources=dl,
        ).collect()
        assert {r.record_key: r.rate for r in swaps.records} == {"2Y": 0.0452, "10Y": 0.0454}

        treasuries = await MarketDataCollectionAgent(
            spec=TreasuryMarketSpec(target_keys=["3M", "2Y", "30Y"]),
            transport=transport,
            sources=dl,
        ).collect()
        assert {r.record_key: r.yield_rate for r in treasuries.records} == {
            "2Y": 0.0463,
            "30Y": 0.0531,
        }

    asyncio.run(_run())


def test_json_envelope_date_and_cached_dated_column_rule() -> None:
    async def _run() -> None:
        chatham = {
            "Rates": [
                {"LengthInMonths": 12, "PreviousDay": "4.574"},
                {"LengthInMonths": 24, "PreviousDay": "4.611"},
                {"LengthInMonths": 120, "PreviousDay": "4.641"},
            ],
            "PreviousDayDate": "2026-11-19",
        }
        res = await MarketDataCollectionAgent(
            spec=SwapMarketSpec(target_keys=["1Y", "2Y", "10Y"]),
            transport=MockTransport(responses={CHATHAM_OIS_URL: json_payload(CHATHAM_OIS_URL, chatham)}),
            sources=[MarketSource(name="chatham", url=CHATHAM_OIS_URL, format_hint=PayloadFormat.JSON)],
        ).collect()
        assert {r.record_key: r.rate for r in res.records} == {
            "1Y": 0.04574,
            "2Y": 0.04611,
            "10Y": 0.04641,
        }
        assert all(r.as_of_date == date(2026, 11, 19) for r in res.records)

        spec = SwapMarketSpec(target_keys=["2Y", "10Y"])
        extractor = HybridExtractor(rule_cache=RuleCache())
        distiller = DocumentDistiller()
        day1 = distiller.distill(
            _widget_payload().clone(detected_format=PayloadFormat.HTML),
            signal_keywords=spec.signal_keywords,
        )
        assert (await extractor.extract(day1, spec, source_name="dl")).tier == ExtractionTier.DETERMINISTIC_TABLE

        day2 = distiller.distill(
            _widget_payload(day="23-Nov-26", ois_2y="4.60%", ois_10y="4.70%").clone(
                detected_format=PayloadFormat.HTML
            ),
            signal_keywords=spec.signal_keywords,
        )
        assert day2.layout_fingerprint == day1.layout_fingerprint
        second = await extractor.extract(day2, spec, source_name="dl")
        assert second.tier == ExtractionTier.CACHED_RULE
        assert {r.record_key: r.rate for r in second.records} == {"2Y": 0.046, "10Y": 0.047}

    asyncio.run(_run())


def test_swap_collector_resolution_and_discrepancies() -> None:
    async def _run() -> None:
        col = await SwapMarketCollector(
            tenors=[Period(years=1), Period(years=2), Period(years=10)],
            transport=_collector_transport(ois_2y="4.95%"),
        ).collect()
        assert [(c.source, c.n_records) for c in col.sources] == [
            ("openbb", 3),
            ("derivative_logic", 2),
        ]
        res = col.resolve()
        assert res.get("1Y").primary_source == "openbb"
        assert res.get("2Y").primary_source == "derivative_logic"
        assert "MIXED_AS_OF_DATES" in [i.code for i in res.issues]
        assert "CROSS_SOURCE_DISCREPANCY" not in [i.code for i in res.issues]
        assert col.resolve(ResolutionPolicy(prefer_latest_as_of=False)).get("2Y").primary_source == "openbb"

        same_day = (
            await SwapMarketCollector(
                tenors=[Period(years=2), Period(years=10)],
                transport=_collector_transport(
                    openbb_as_of="2026-11-20", ois_2y="4.95%", ois_10y="4.641%"
                ),
            ).collect()
        ).resolve()
        assert same_day.get("2Y").primary_source == "openbb"
        assert [i.field_name for i in same_day.issues if i.code == "CROSS_SOURCE_DISCREPANCY"] == ["2Y.rate"]

    asyncio.run(_run())


def test_swap_records_bootstrap_ois_curve() -> None:
    quotes = [
        q
        for t, r in [("1Y", 0.0457), ("2Y", 0.0452), ("5Y", 0.0445), ("10Y", 0.0454)]
        if (q := SwapRateRecord(record_key=t, tenor=t, rate=r).to_quote()) is not None
    ]
    calendar = Calendar(as_of_date=date(2026, 11, 20))
    curve = OisCurve(calendar=calendar)
    curve.fit(quotes)
    assert 0.78 < curve.discount_factor(calendar.advance(Period(years=5))) < 0.82
