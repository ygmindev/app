from lib_quant.market.constants import ExtractionTier
from lib_quant.market.models.data_spec.base_data_spec import BaseDataSpec
from lib_quant.market.models.market_record.market_record import MarketRecord
from lib_quant.market.models.provenance.provenance import ValidationIssue
from lib_quant.market.models.semantic_block.semantic_block import DistilledDocument
from lib_shared.core.utils.base_model.base_model import BaseModel
from lib_shared.core.utils.field.field import Field


class ExtractionResult(BaseModel):
    records: list[MarketRecord] = Field(default_factory=list)
    tier: ExtractionTier | None = Field(default=None)
    issues: list[ValidationIssue] = Field(default_factory=list)


class BaseExtractor(BaseModel):
    async def extract(
        self,
        doc: DistilledDocument,
        spec: BaseDataSpec,
        *,
        source_name: str,
    ) -> ExtractionResult:
        raise NotImplementedError
