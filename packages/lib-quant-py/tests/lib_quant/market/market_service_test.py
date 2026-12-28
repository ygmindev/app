import asyncio
from typing import Any
from unittest.mock import patch

import pytest
from lib_ai.graph.utils.directed_acyclic_graph.directed_acyclic_graph import (
    DirectedAcyclicGraph,
)
from lib_ai.graph.utils.parallel_node.parallel_node import ParallelNode
from lib_ai.model.llm.constants import LLM_PROVIDER
from lib_ai.model.llm.llm import Llm
from lib_quant.market import (
    CachedTransport,
    Endpoint,
    HeuristicExtractor,
    LlmExtractor,
    MarketCollectionState,
    MarketDomain,
    MarketSource,
    PayloadFormat,
    SofrDataset,
    SofrMarketService,
    SwapDataset,
    SwapMarketService,
    TreasuryDataset,
    TreasuryMarketService,
)
from lib_quant.market.models.extractor.llm_extractor import LlmExtractionOutput
from lib_quant.market.models.transport.derivative_logic_transport import derivative_logic_url
from lib_quant.market.utils.market_service import (
    OPENBB_OIS_URL,
    OPENBB_SOFR_URL,
    OPENBB_TREASURY_URL,
)
from lib_quant.market.utils.market_service.derivative_logic_source import DerivativeLogicSection

from ._helpers import MockTransport, html_payload, json_payload


def test_services_share_cached_transport_and_fallback() -> None:
    prose_url = "https://desk.example.com/prose"
    raw_transport = MockTransport(
        responses={
            OPENBB_TREASURY_URL: json_payload(
                OPENBB_TREASURY_URL, [{"date": "2026-11-19", "year_2": 0.0476}]
            ),
            OPENBB_SOFR_URL: json_payload(
                OPENBB_SOFR_URL,
                [{"date": "2026-11-19", "rate": 4.25, "record_key": "OVERNIGHT"}],
            ),
            OPENBB_OIS_URL: json_payload(
                OPENBB_OIS_URL,
                [{"as_of_date": "2026-11-19", "tenor": "2Y", "rate": 4.50}],
            ),
            **{
                derivative_logic_url(section): json_payload(derivative_logic_url(section), [])
                for section in DerivativeLogicSection
            },
            prose_url: html_payload(
                prose_url,
                "<html><body><h2>Desk 11/20/2026</h2>"
                "<p>Benchmark 2-Yr Note trading at 99.99 (4.63% YTM).</p></body></html>",
            ),
        }
    )
    shared_cache = CachedTransport(inner=raw_transport, ttl_seconds=60.0)
    services = [
        TreasuryMarketService(
            dataset=TreasuryDataset(target_keys=["2Y"]),
            transport=shared_cache,
            extractor=HeuristicExtractor(),
        ),
        SofrMarketService(
            dataset=SofrDataset(target_keys=["OVERNIGHT"]),
            transport=shared_cache,
            extractor=HeuristicExtractor(),
        ),
        SwapMarketService(
            dataset=SwapDataset(target_keys=["2Y"]),
            transport=shared_cache,
            extractor=HeuristicExtractor(),
        ),
    ]

    llm_calls = 0

    async def _fake_invoke(self: Any, system_prompt: str, user_prompt: str) -> LlmExtractionOutput:
        nonlocal llm_calls
        llm_calls += 1
        return LlmExtractionOutput.model_validate(
            {
                "records": [
                    {
                        "tenor": "2Y",
                        "yield_rate": "4.63%",
                        "as_of_date": "11/20/2026",
                        "raw_evidence": "Benchmark 2-Yr Note trading at 99.99 (4.63% YTM)",
                    }
                ]
            }
        )

    llm_service = TreasuryMarketService(
        dataset=TreasuryDataset(target_keys=["2Y"]),
        sources=[
            MarketSource(
                name="desk_llm", endpoints=[Endpoint(url=prose_url, format_hint=PayloadFormat.HTML)]
            )
        ],
        transport=shared_cache,
        extractor=[
            HeuristicExtractor(),
            LlmExtractor(llm=Llm(secrets={LLM_PROVIDER.OPENROUTER: "test-key"})),
        ],
    )

    dag = DirectedAcyclicGraph[MarketCollectionState](
        name="rates_collection",
        state_type=MarketCollectionState,
        nodes=[
            ParallelNode[MarketCollectionState](
                name="all_markets",
                nodes=[s.collector for s in services],
            )
        ],
    )
    assert dag.structure_graph is not None
    assert len(llm_service.collector.chargeable_nodes) == 1

    async def _run() -> tuple[MarketCollectionState, Any]:
        try:
            state = await dag.run(MarketCollectionState())
            with patch.object(LlmExtractor, "_invoke", _fake_invoke):
                fb = await llm_service.collect()
            return state, fb
        finally:
            await asyncio.gather(dag.aclose(), llm_service.aclose())

    state, fb = asyncio.run(_run())
    assert {c.domain for c in state.collections} == {
        MarketDomain.TREASURY,
        MarketDomain.SOFR,
        MarketDomain.SWAP,
    }
    for section in DerivativeLogicSection:
        assert raw_transport.call_log.count(derivative_logic_url(section)) == 1
    assert raw_transport.call_log.count(prose_url) == 1
    assert llm_calls == 1
    assert [r.record_key for r in fb.sources[0].records] == ["2Y"]


def test_cached_transport_ttl_failure_bypass_and_guards() -> None:
    url = "https://desk.example.com/rates.json"
    missing_url = "https://desk.example.com/missing.json"
    raw = MockTransport(
        responses={url: json_payload(url, [{"date": "2026-11-19", "year_2": 0.04}])}
    )
    expired_cache = CachedTransport(inner=raw, ttl_seconds=0.0)
    live_cache = CachedTransport(inner=raw, ttl_seconds=60.0)

    async def _run() -> None:
        await expired_cache.fetch(url)
        await expired_cache.fetch(url)
        assert raw.call_log == [url, url]

        await live_cache.fetch(missing_url)
        await live_cache.fetch(missing_url)
        assert raw.call_log.count(missing_url) == 2

        with pytest.raises(ValueError, match="requires `extractor`"):
            await TreasuryMarketService(extractor=[], transport=raw).collect()

        with pytest.raises(ValueError, match="unique source names"):
            source = MarketSource(name="desk", endpoints=[Endpoint(url=url)])
            await TreasuryMarketService(sources=[source, source], transport=raw).collect()

        with pytest.raises(ValueError, match="requires `database`"):
            await TreasuryMarketService().at()

    asyncio.run(_run())
