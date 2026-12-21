from lib_quant.market.models.collection.market_collection import (
    MarketCollection,
    SourceCollection,
)
from lib_shared.core.utils.base_model.base_model import BaseModel
from lib_shared.core.utils.field.field import Field


class MarketCollectionState(BaseModel):
    sources: list[SourceCollection] = Field(default_factory=list)
    collections: list[MarketCollection] = Field(default_factory=list)

    def sources_for(self, domain: str) -> list[SourceCollection]:
        by_source: dict[str, SourceCollection] = {}
        for item in self.sources:
            if item.domain == domain:
                by_source[item.source] = item
        return sorted(by_source.values(), key=lambda s: s.rank)
