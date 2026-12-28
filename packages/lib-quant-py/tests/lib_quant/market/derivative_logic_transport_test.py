import asyncio
from datetime import date
from typing import Any

import httpx
from lib_quant.market import (
    HeuristicExtractor,
    SofrDataset,
    SwapDataset,
    TreasuryDataset,
)
from lib_quant.market.models.collection.extract_source_node import ExtractSourceNode
from lib_quant.market.models.collection.market_collection import SourceCollection
from lib_quant.market.models.dataset.dataset import Dataset
from lib_quant.market.models.transport.derivative_logic_transport import (
    DERIVATIVE_LOGIC_FEED_URL,
    DerivativeLogicTransport,
)
from lib_quant.market.utils.market_data_store.market_data_store import MarketDataStore
from lib_quant.market.utils.market_service.derivative_logic_source import (
    DerivativeLogicSection,
    derivative_logic_source,
)


def _row(section: str, name: str, current: float, last_week: float) -> dict[str, Any]:
    return {
        "type": section,
        "name": name,
        "current_date": "28-Dec-2026",
        "current_value": current,
        "last_week_value": last_week,
    }


FEED = [
    _row("Short Term Rates", "SOFR Overnight", 4.22, 4.18),
    _row("Short Term Rates", "1-month Term SOFR", 4.2, 4.18),
    _row("Short Term Rates", "30-Day Average SOFR", 4.09, 4.03),
    _row("SOFR Swap Rates (1-Month)", "2-Year", 4.612, 4.612),
    _row("SOFR Swap Rates (1-Month)", "10-Year", 4.566, 4.536),
    _row("Treasuries", "2-Year Treasury", 4.85, 4.8),
    _row("Treasuries", "10-Year Treasury", 5.02, 4.9),
    _row("Notable", "30-Yr Fixed Rate Mtge.", 8.02, 8.0),
]


def _collect(dataset: Dataset, section: DerivativeLogicSection, feed: Any) -> SourceCollection:
    def _respond(request: httpx.Request) -> httpx.Response:
        assert str(request.url) == DERIVATIVE_LOGIC_FEED_URL
        return httpx.Response(200, json=feed)

    async def _run() -> SourceCollection:
        transport = DerivativeLogicTransport(http_transport=httpx.MockTransport(_respond))
        try:
            return await ExtractSourceNode(
                dataset=dataset,
                sources=[derivative_logic_source(section)],
                transport=transport,
                extractor=HeuristicExtractor(),
            ).collect()
        finally:
            await transport.aclose()

    return asyncio.run(_run())


def test_reads_current_values_of_the_requested_section_only() -> None:
    treasury = _collect(TreasuryDataset(), DerivativeLogicSection.TREASURY, FEED)
    assert {r.record_key: r["yield_rate"] for r in treasury.records} == {
        "2Y": 0.0485,
        "10Y": 0.0502,
    }
    assert all(r.as_of_date == date(2026, 12, 28) for r in treasury.records)

    sofr = _collect(SofrDataset(), DerivativeLogicSection.SHORT_TERM, FEED)
    assert {r.record_key: r["rate"] for r in sofr.records} == {
        "OVERNIGHT": 0.0422,
        "AVG_30D": 0.0409,
    }


def test_missing_section_is_saved_as_an_error() -> None:
    swap = _collect(SwapDataset(), DerivativeLogicSection.SWAP_ANNUAL, FEED)
    assert not swap.records
    saved = MarketDataStore._to_run_source(swap)
    assert saved.error == "EMPTY (No 'SOFR Swap Rates (Annual)' section in the feed)"


def test_unexpected_feed_format_is_reported() -> None:
    for feed in ({"message": "moved"}, [{"label": "2-Year"}]):
        result = _collect(TreasuryDataset(), DerivativeLogicSection.TREASURY, feed)
        assert not result.records
        assert "Unexpected feed format" in result.failure_summary
