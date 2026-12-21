from datetime import date

from lib_model.core.utils.database_entity.database_entity import DatabaseEntity
from lib_shared.core.utils.base_model.base_model import BaseModel
from lib_shared.core.utils.field.field import Field

from .constants import MARKET_DATA_POINT_KEYS, MARKET_DATA_POINT_RESOURCE_NAME


class MarketObservationBase(BaseModel):
    run_id: str = Field()
    domain: str = Field()
    record_key: str = Field()
    as_of_date: date = Field()
    field_name: str = Field()
    value: float | None = Field(default=None)
    value_text: str | None = Field(default=None)
    source: str = Field()
    source_url: str = Field()
    raw_value: str | None = Field(default=None)

    @property
    def typed_value(self) -> float | str | None:
        return self.value if self.value is not None else self.value_text

    @property
    def identity(self) -> tuple[str, str, str, str, str]:
        """Natural key of the observation row."""
        return (
            self.domain,
            self.record_key,
            self.as_of_date.isoformat(),
            self.field_name,
            self.source,
        )


class MarketDataPoint(
    MarketObservationBase,
    DatabaseEntity,
    name=MARKET_DATA_POINT_RESOURCE_NAME,
    unique_keys=MARKET_DATA_POINT_KEYS,
    is_graphql=False,
):
    pass
