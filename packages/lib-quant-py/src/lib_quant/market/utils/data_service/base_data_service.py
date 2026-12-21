from collections.abc import Sequence
from datetime import date
from typing import Any

from lib_ai.agent.utils.closeable.closeable import Closeable
from lib_ai.data.table_data import TableData
from lib_quant.datetime.models.period.period import Period
from lib_quant.market.models.collection.data_collection_graph import DataCollectionGraph
from lib_quant.market.models.collection.market_collection import MarketCollection
from lib_quant.market.models.data_spec.base_data_spec import BaseDataSpec
from lib_quant.market.models.extractor.base_extractor import BaseExtractor
from lib_quant.market.models.market_source.market_source import MarketSource
from lib_quant.market.models.resolution.resolved_market import ResolvedMarket
from lib_quant.market.models.transport.base_transport import BaseTransport
from lib_quant.market.utils.market_data_loader.market_data_loader import MarketDataLoader
from lib_shared.core.utils.base_model.base_model import BaseModel
from lib_shared.core.utils.field.field import Field
from lib_shared.core.utils.private_field.private_field import PrivateField
from lib_shared.database.utils.database.database import Database


class BaseDataService(Closeable, BaseModel):
    """
    Domain facade over `DataCollectionGraph` (extraction DAG) and `MarketDataLoader` (queries).

    - `service.collector` lazily builds the `DataCollectionGraph` (`DirectedAcyclicGraph` /
      `GraphNode`), so read-only queries (`at`, `history`, `resolve`) never instantiate
      extractors, transports, or LangGraph state machines, while multi-service workflows
      compose directly via `ParallelNode(nodes=[s.collector for s in services])`.
    - `service.loader` returns the `MarketDataLoader` bound to `spec` and `sources`.
    """

    spec: BaseDataSpec
    sources: list[MarketSource] = Field(default_factory=list)
    database: Database | None = Field(default_factory=Database.current)
    extractor: BaseExtractor | list[BaseExtractor] | None = Field(default=None)
    transport: BaseTransport | None = Field(default=None)
    max_age_days: int = Field(default=7)

    _collector: DataCollectionGraph | None = PrivateField(default=None)

    @property
    def domain(self) -> str:
        return self.spec.domain

    @property
    def collector(self) -> DataCollectionGraph:
        if self._collector is None:
            kwargs: dict[str, Any] = {
                "spec": self.spec,
                "sources": self.sources,
                "database": self.database,
            }
            if self.extractor is not None:
                kwargs["extractor"] = self.extractor
            if self.transport is not None:
                kwargs["transport"] = self.transport
            self._collector = DataCollectionGraph(**kwargs)
        return self._collector

    @property
    def loader(self) -> MarketDataLoader:
        if self.database is None:
            raise ValueError(f"{type(self).__name__} requires `database` to read saved market data")
        configured = list(dict.fromkeys(source.name for source in self.sources))
        kwargs: dict[str, Any] = {
            "spec": self.spec,
            "database": self.database,
            "max_age_days": self.max_age_days,
        }
        if configured:
            kwargs["sources"] = configured
        return MarketDataLoader(**kwargs)

    async def collect(self) -> MarketCollection:
        return await self.collector.collect()

    async def resolve(
        self,
        keys: Sequence[str | Period] | None = None,
        *,
        as_of_date: date | None = None,
        sources: Sequence[str] | None = None,
    ) -> ResolvedMarket:
        return await self.loader.resolve(keys, as_of_date=as_of_date, sources=sources)

    async def at(
        self,
        keys: Sequence[str | Period] | None = None,
        *,
        fields: Sequence[str] | None = None,
        as_of_date: date | None = None,
        sources: Sequence[str] | None = None,
    ) -> TableData:
        return await self.loader.at(keys, fields=fields, as_of_date=as_of_date, sources=sources)

    async def history(
        self,
        keys: Sequence[str | Period] | None = None,
        *,
        fields: Sequence[str] | None = None,
        start: date | None = None,
        end: date | None = None,
        sources: Sequence[str] | None = None,
    ) -> TableData:
        return await self.loader.history(keys, fields=fields, start=start, end=end, sources=sources)

    async def aclose(self) -> None:
        if self._collector is not None:
            await self._collector.aclose()
            return
        if isinstance(self.extractor, Closeable):
            await self.extractor.aclose()
        elif isinstance(self.extractor, list):
            for ext in self.extractor:
                if isinstance(ext, Closeable):
                    await ext.aclose()
        if self.transport is not None:
            await self.transport.aclose()
