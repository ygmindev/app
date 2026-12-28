from typing import Any

from lib_ai.agent.utils.closeable.closeable import Closeable
from lib_ai.graph.utils.directed_acyclic_graph.directed_acyclic_graph import (
    DirectedAcyclicGraph,
)
from lib_ai.graph.utils.fallback_node.fallback_node import FallbackNode
from lib_ai.graph.utils.graph_node.graph_node import GraphNode
from lib_ai.graph.utils.parallel_node.parallel_node import ParallelNode
from lib_quant.market.models.collection.extract_source_node import ExtractSourceNode
from lib_quant.market.models.collection.market_collection import MarketCollection
from lib_quant.market.models.collection.market_collection_state import (
    MarketCollectionState,
)
from lib_quant.market.models.dataset.dataset import Dataset
from lib_quant.market.models.distiller.document_distiller import DocumentDistiller
from lib_quant.market.models.extractor.base_extractor import BaseExtractor
from lib_quant.market.models.extractor.heuristic_extractor import HeuristicExtractor
from lib_quant.market.models.extractor.llm_extractor import LlmExtractor
from lib_quant.market.models.market_source.market_source import MarketSource
from lib_quant.market.models.transport.base_transport import BaseTransport
from lib_quant.market.models.transport.cached_transport import (
    CachedTransport,
    default_market_transport,
)
from lib_quant.market.utils.market_data_store.market_data_store import MarketDataStore
from lib_shared.core.utils.field.field import Field
from lib_shared.core.utils.logger.logger import logger
from lib_shared.database.utils.database.database import Database


def _default_extractors() -> list[BaseExtractor]:
    return [HeuristicExtractor(), LlmExtractor()]


class _FinalizeCollectionNode(GraphNode[MarketCollectionState]):
    dataset: Dataset = Field()
    database: Database | None = Field(default=None)

    async def run(self, params: MarketCollectionState) -> MarketCollectionState:
        collection = MarketCollection(
            dataset=self.dataset,
            sources=params.sources_for(self.dataset.domain),
        )
        if self.database is not None:
            await MarketDataStore(database=self.database).save(collection)
        return params.clone(collections=[*params.collections, collection])


class DataCollectionGraph(DirectedAcyclicGraph[MarketCollectionState]):
    """
    Domain extraction `DirectedAcyclicGraph` (`ParallelNode` of per-source `FallbackNode`s
    -> `ExtractSourceNode` leaves, followed by finalization and optional DB save).

    Runs standalone via `await collector.collect()` or composes directly as a `GraphNode`
    inside a parent `DirectedAcyclicGraph` / `ParallelNode`.

    `extractor` reads every source that does not bring its own `extractors`.
    """

    dataset: Dataset = Field()
    sources: list[MarketSource] = Field(default_factory=list)
    database: Database | None = Field(default=None)
    extractor: BaseExtractor | list[BaseExtractor] = Field(default_factory=_default_extractors)
    transport: BaseTransport = Field(default_factory=default_market_transport)
    name: str = Field(default="")
    state_type: type[MarketCollectionState] = Field(default=MarketCollectionState)

    def model_post_init(self, __context: Any) -> None:
        if not self.name:
            self.name = self.dataset.domain.lower()
        if not self.nodes:
            self.nodes = list(self._build_nodes())
        super().model_post_init(__context)

    def _extractors(self) -> list[BaseExtractor]:
        return self.extractor if isinstance(self.extractor, list) else [self.extractor]

    def _source_nodes(self, transport: BaseTransport) -> list[FallbackNode[MarketCollectionState]]:
        extractors = self._extractors()
        if not extractors:
            raise ValueError(f"{type(self).__name__} requires `extractor` to collect market data")
        distiller = DocumentDistiller()
        names = [source.name for source in self.sources]
        if len(set(names)) != len(names):
            raise ValueError(f"{type(self).__name__} requires unique source names, got {names}")

        domain = self.dataset.domain
        return [
            FallbackNode[MarketCollectionState](
                name=source.name,
                nodes=[
                    ExtractSourceNode(
                        name=type(ext).__name__,
                        dataset=self.dataset,
                        sources=[source],
                        rank=rank,
                        transport=transport,
                        extractor=ext,
                        distiller=distiller,
                    )
                    for ext in (extractors if source.extractors is None else source.extractors)
                ],
                should_fallback=lambda state, s=source.name: (
                    not any(c.source == s and c.n_records for c in state.sources_for(domain))
                ),
            )
            for rank, source in enumerate(self.sources, start=1)
        ]

    def _build_nodes(self) -> list[GraphNode[MarketCollectionState]]:
        resolved_transport = (
            self.transport
            if isinstance(self.transport, CachedTransport)
            else CachedTransport(inner=self.transport)
        )
        branches = self._source_nodes(resolved_transport)
        finalize = _FinalizeCollectionNode(
            name=f"{self.dataset.domain.lower()}_finalize",
            dataset=self.dataset,
            database=self.database,
        )
        if not branches:
            return [finalize]
        return [
            ParallelNode[MarketCollectionState](
                name=f"{self.dataset.domain.lower()}_sources",
                nodes=branches,
            ),
            finalize,
        ]

    async def collect(self) -> MarketCollection:
        self.reset()
        state = await self.run(MarketCollectionState())
        if self.chargeable_nodes:
            cost = self.cost
            logger.info(
                "llm_usage domain=%s total_tokens=%d cost=%s",
                self.dataset.domain,
                self.total_tokens,
                f"${cost:.6f}" if cost is not None else "n/a",
            )
        return state.collections[-1]

    async def aclose(self) -> None:
        await super().aclose()
        own = [ext for source in self.sources for ext in source.extractors or []]
        for ext in [*self._extractors(), *own]:
            if isinstance(ext, Closeable):
                await ext.aclose()
        if self.transport is not default_market_transport():
            await self.transport.aclose()
