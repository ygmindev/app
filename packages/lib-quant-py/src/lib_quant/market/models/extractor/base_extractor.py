from typing import Generic, TypeVar

from lib_shared.core.utils.base_model.base_model import BaseModel
from lib_shared.core.utils.field.field import Field
from pydantic import SerializeAsAny

from lib_quant.market.constants import ExtractionTier
from lib_quant.market.models.mapping_rule.mapping_rule import MappingRule
from lib_quant.market.models.market_record.base_market_record import BaseMarketRecord
from lib_quant.market.models.market_spec.base_market_spec import BaseMarketSpec
from lib_quant.market.models.provenance.provenance import ValidationIssue
from lib_quant.market.models.semantic_block.semantic_block import DistilledDocument

TRecord = TypeVar("TRecord", bound=BaseMarketRecord)


class ExtractionResult(BaseModel, Generic[TRecord]):
    records: list[SerializeAsAny[TRecord]] = Field(default_factory=list)
    tier: ExtractionTier | None = Field(default=None)
    learned_rule: MappingRule | None = Field(default=None)
    issues: list[ValidationIssue] = Field(default_factory=list)


class BaseExtractor(BaseModel):
    async def extract(
        self,
        doc: DistilledDocument,
        spec: BaseMarketSpec[TRecord],
        *,
        source_name: str,
        static_hints: dict[str, str] | None = None,
    ) -> ExtractionResult[TRecord]:
        raise NotImplementedError
