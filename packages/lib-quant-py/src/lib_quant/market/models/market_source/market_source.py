from lib_quant.market.constants import PayloadFormat
from lib_shared.core.utils.base_model.base_model import BaseModel
from lib_shared.core.utils.field.field import Field


class MarketSource(BaseModel):
    name: str
    url: str
    format_hint: PayloadFormat = Field(default=PayloadFormat.AUTO)
    headers: dict[str, str] = Field(default_factory=dict)
