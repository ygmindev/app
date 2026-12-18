import asyncio
from pathlib import Path

from lib_ai.model.llm.llm import Llm
from lib_quant.market.constants import (
    DERIVATIVE_LOGIC_HEADERS,
    DERIVATIVE_LOGIC_RATES_URL,
    MarketSourceName,
    PayloadFormat,
)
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
from lib_quant.market.models.distiller.document_distiller import DocumentDistiller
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
from lib_shared.core.utils.base_model.base_model import BaseModel
from lib_shared.core.utils.field.field import Field
from lib_shared.core.utils.logger.logger import logger
from pydantic import SerializeAsAny


def derivative_logic_source() -> MarketSource:
    return MarketSource(
        name=MarketSourceName.DERIVATIVE_LOGIC,
        url=DERIVATIVE_LOGIC_RATES_URL,
        headers=dict(DERIVATIVE_LOGIC_HEADERS),
        format_hint=PayloadFormat.HTML,
    )


class BaseMarketCollector[TRecord: BaseMarketRecord](BaseModel):
    sources: list[MarketSource] = Field(default_factory=list)
    transport: SerializeAsAny[BaseTransport] = Field(default_factory=CompositeTransport)
    rule_cache_path: Path | None = Field(default=None)
    llm: Llm | None = Field(default=None)
    llm_prompt_runner: LlmPromptRunner | None = Field(default=None)

    def build_spec(self) -> BaseMarketSpec[TRecord]:
        raise NotImplementedError

    def _build_extractor(self) -> HybridExtractor:
        return HybridExtractor(
            rule_cache=RuleCache(storage_path=self.rule_cache_path),
            llm_extractor=LlmExtractor(
                llm=self.llm,
                prompt_runner=self.llm_prompt_runner,
            ),
        )

    def build_agent(
        self,
        sources: list[MarketSource] | None = None,
        *,
        spec: BaseMarketSpec[TRecord] | None = None,
        extractor: HybridExtractor | None = None,
        distiller: DocumentDistiller | None = None,
    ) -> MarketDataCollectionAgent[TRecord]:
        return MarketDataCollectionAgent(
            spec=spec or self.build_spec(),
            sources=self.sources if sources is None else sources,
            transport=self.transport,
            distiller=distiller or DocumentDistiller(),
            extractor=extractor or self._build_extractor(),
            stop_when_complete=False,
        )

    async def _collect_source(
        self,
        spec: BaseMarketSpec[TRecord],
        source: MarketSource,
        rank: int,
        *,
        extractor: HybridExtractor,
        distiller: DocumentDistiller,
    ) -> SourceCollection:
        try:
            agent = self.build_agent([source], spec=spec, extractor=extractor, distiller=distiller)
            result = await agent.collect()
            error = None
        except Exception as exc:
            logger.warn("market_collector.source_failed source=%s", source.name)
            result = MarketDataCollectionResult(
                domain=spec.domain,
                target_keys=list(spec.target_keys),
                missing_keys=list(spec.target_keys),
            )
            error = f"{type(exc).__name__}: {exc}"[:300]
        return SourceCollection(source=source.name, rank=rank, result=result, error=error)

    async def collect(self) -> MarketCollection:
        spec = self.build_spec()
        extractor = self._build_extractor()
        distiller = DocumentDistiller()
        collected = await asyncio.gather(
            *(
                self._collect_source(spec, source, rank, extractor=extractor, distiller=distiller)
                for rank, source in enumerate(self.sources, start=1)
            )
        )
        return MarketCollection(domain=spec.domain, spec=spec, sources=list(collected))
