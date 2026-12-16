from datetime import date

from lib_shared.core.utils.field.field import Field

from lib_model.core.utils.database_entity.database_entity import DatabaseEntity

from .constants import MARKET_DATA_POINT_KEYS, MARKET_DATA_POINT_RESOURCE_NAME

class MarketDataPoint(
    DatabaseEntity,
    name=MARKET_DATA_POINT_RESOURCE_NAME,
    unique_keys=MARKET_DATA_POINT_KEYS,
    is_graphql=False,
):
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
