from datetime import date

from lib_shared.core.utils.base_model.base_model import BaseModel
from lib_shared.core.utils.field.field import Field

from lib_quant.market.constants import MarketDomain


class MarketObservation(BaseModel):
    run_id: str
    domain: MarketDomain
    record_key: str
    as_of_date: date
    field_name: str
    value: float | None = Field(default=None)
    value_text: str | None = Field(default=None)
    source: str
    source_rank: int
    source_url: str
    raw_value: str | None = Field(default=None)

    @property
    def typed_value(self) -> float | str | None:
        return self.value if self.value is not None else self.value_text

    @property
    def identity(self) -> tuple[str, str, str, str, str]:
        """Natural key of the table row."""
        return (
            self.domain,
            self.record_key,
            self.as_of_date.isoformat(),
            self.field_name,
            self.source,
        )
