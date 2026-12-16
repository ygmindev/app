import asyncio
from pathlib import Path
from typing import Generic, TypeVar

from lib_ai.model.llm.llm import Llm
from lib_shared.core.utils.base_model.base_model import BaseModel
from lib_shared.core.utils.field.field import Field
from lib_shared.core.utils.logger.logger import logger
from pydantic import SerializeAsAny

from lib_quant.market.models.agent.market_data_collection_agent import (
    MarketDataCollectionAgent,
)
from lib_quant.market.models.collection.market_collection import (
    MarketCollection,
    SourceCollection,
)
from lib_quant.market.models.collection_result.market_data_collection_result import (
    MarketDataCollectionResult,
)
from lib_quant.market.models.extractor.hybrid_extractor import HybridExtractor
from lib_quant.market.models.extractor.llm_extractor import (
    LlmExtractor,
    LlmPromptRunner,
)
from lib_quant.market.models.mapping_rule.mapping_rule import RuleCache
from lib_quant.market.models.market_record.base_market_record import BaseMarketRecord
from lib_quant.market.models.market_source.market_source import MarketSource
from lib_quant.market.models.market_spec.base_market_spec import BaseMarketSpec
from lib_quant.market.models.transport.base_transport import BaseTransport
from lib_quant.market.models.transport.composite_transport import CompositeTransport

TRecord = TypeVar("TRecord", bound=BaseMarketRecord)

class BaseMarketCollector(BaseModel, Generic[TRecord]):
    """
    Domain-specific collector facade over `MarketDataCollectionAgent`.

    Subclasses define the spec and the ranked `default_sources` (OpenBB, then FRED,
    then Derivative Logic). `collect` runs every enabled source on its own and keeps
    each source's full result in a `MarketCollection`; choosing among them is the
    separate `resolve` step, so no source's data is dropped by an earlier one.
    """

    sources: list[MarketSource] = Field(default_factory=list)
    transport: SerializeAsAny[BaseTransport] = Field(default_factory=CompositeTransport)
    rule_cache_path: Path | None = Field(default=None)
    llm: Llm | None = Field(default=None)
    llm_prompt_runner: LlmPromptRunner | None = Field(default=None)

    def build_spec(self) -> BaseMarketSpec[TRecord]:
        raise NotImplementedError

    def default_sources(self) -> list[MarketSource]:
        raise NotImplementedError

    def build_agent(
        self, sources: list[MarketSource] | None = None
    ) -> MarketDataCollectionAgent[TRecord]:
        active_sources = (
            sources if sources is not None else self.sources or self.default_sources()
        )
        rule_cache = RuleCache(storage_path=self.rule_cache_path)
        extractor = HybridExtractor(
            rule_cache=rule_cache,
            llm_extractor=LlmExtractor(
                llm=self.llm,
                prompt_runner=self.llm_prompt_runner,
            ),
        )
        return MarketDataCollectionAgent(
            spec=self.build_spec(),
            sources=active_sources,
            transport=self.transport,
            extractor=extractor,
            stop_when_complete=False,
        )

    async def _collect_source(
        self, spec: BaseMarketSpec[TRecord], source: MarketSource, rank: int
    ) -> SourceCollection:
        try:
            result = await self.build_agent([source]).collect()
            error = None
        except Exception as exc:
            logger.warn("market_collector.source_failed source=%s", source.name)
            result = MarketDataCollectionResult(
                domain=spec.domain,
                target_keys=list(spec.target_keys),
                missing_keys=list(spec.target_keys),
            )
            error = f"{type(exc).__name__}: {exc}"[:300]
        return SourceCollection(
            source=source.name, rank=rank, result=result, error=error
        )

    async def collect(self) -> MarketCollection:
        spec = self.build_spec()
        sources = self.sources or self.default_sources()
        collected = await asyncio.gather(
            *(
                self._collect_source(spec, source, rank)
                for rank, source in enumerate(sources, start=1)
            )
        )
        return MarketCollection(domain=spec.domain, spec=spec, sources=list(collected))
