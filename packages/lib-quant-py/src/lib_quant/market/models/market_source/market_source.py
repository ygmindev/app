from lib_quant.market.models.endpoint.endpoint import Endpoint
from lib_quant.market.models.extractor.base_extractor import BaseExtractor
from lib_shared.core.utils.base_model.base_model import BaseModel
from lib_shared.core.utils.field.field import Field


class MarketSource(BaseModel):
    """A named provider: the endpoints to fetch and, optionally, how to read them."""

    name: str
    endpoints: list[Endpoint]
    extractors: list[BaseExtractor] | None = Field(
        default=None,
        description="Tried in order; None uses the default chain of the service or graph.",
    )
