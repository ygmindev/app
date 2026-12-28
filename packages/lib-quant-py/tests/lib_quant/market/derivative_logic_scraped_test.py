import asyncio
from typing import Any
from unittest.mock import patch

from lib_ai.model.llm.constants import LLM_PROVIDER
from lib_ai.model.llm.llm import Llm
from lib_quant.market import (
    HeuristicExtractor,
    HttpTransport,
    LlmExtractor,
    SwapDataset,
    SwapMarketService,
)
from lib_quant.market.constants import PayloadFormat, TransportStatus
from lib_quant.market.models.extractor.llm_extractor import LlmExtractionOutput
from lib_quant.market.models.semantic_block.semantic_block import RawPayload
from lib_quant.market.models.transport.browser_transport import BrowserTransport
from lib_quant.market.utils.market_service.derivative_logic_source import (
    derivative_logic_scraped_source,
)

from ._helpers import MockTransport


def _row(kind: str, *cells: str) -> str:
    return (
        f'<div class="{kind}">' + "".join(f'<div class="dCell">{c}</div>' for c in cells) + "</div>"
    )


_PAGE = (
    "<html><body>"
    + _row("HeaderRow", "Rate", "28-Dec-26", "Yest", "Last Week")
    + '<div class="sectionBreakRow">SOFR Swap Rates (1-Month)</div>'
    + _row("TableRow", "2-Year", "4.61%", "4.61%", "4.62%")
    + '<div class="sectionBreakRow">SOFR Swap Rates (Annual)</div>'
    + _row("TableRow", "2-Year", "4.71%", "4.72%", "4.73%")
    + _row("TableRow", "5-Year", "4.59%", "4.58%", "4.57%")
    + "</body></html>"
)


def test_scraped_source_is_read_by_the_llm_only() -> None:
    source = derivative_logic_scraped_source()
    (url,) = [endpoint.url for endpoint in source.endpoints]
    assert BrowserTransport().is_supported(url)
    assert not HttpTransport().is_supported(url)
    assert [type(ext) for ext in source.extractors or []] == [LlmExtractor]
    prompts: list[str] = []

    async def _invoke(self: Any, system_prompt: str, user_prompt: str) -> LlmExtractionOutput:
        prompts.append(user_prompt)
        return LlmExtractionOutput(
            records=[
                {
                    "tenor": "2Y",
                    "rate": "4.71%",
                    "as_of_date": "2026-12-28",
                    "raw_evidence": "2-Year | 4.71% | 4.72% | 4.73%",
                },
                {
                    "tenor": "5Y",
                    "rate": "4.95%",
                    "as_of_date": "2026-12-28",
                    "raw_evidence": "5-Year | 4.59% | 4.58% | 4.57%",
                },
            ]
        )

    service = SwapMarketService(
        database=None,
        dataset=SwapDataset(target_keys=["2Y", "5Y"]),
        extractor=HeuristicExtractor(),
        sources=[
            source.clone(
                extractors=[LlmExtractor(llm=Llm(secrets={LLM_PROVIDER.OPENROUTER: "test-key"}))]
            )
        ],
        transport=MockTransport(
            responses={
                url: RawPayload(
                    url=url,
                    status=TransportStatus.SUCCESS,
                    detected_format=PayloadFormat.HTML,
                    text=_PAGE,
                )
            }
        ),
    )

    async def _run() -> Any:
        try:
            with patch.object(LlmExtractor, "_invoke", _invoke):
                return await service.collect()
        finally:
            await service.aclose()

    collection = asyncio.run(_run())
    assert len(prompts) == 1
    assert "(Annual)" in prompts[0] and "1-Month" not in prompts[0]
    assert {r.record_key: r["rate"] for r in collection.sources[0].records} == {"2Y": 0.0471}
