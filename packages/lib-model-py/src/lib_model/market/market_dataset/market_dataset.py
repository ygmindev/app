from datetime import datetime

from lib_model.core.utils.database_entity.database_entity import DatabaseEntity
from lib_shared.core.utils.field.field import Field

from .constants import MARKET_DATASET_RESOURCE_NAME, DatasetRunStatus


class MarketDataset(
    DatabaseEntity,
    name=MARKET_DATASET_RESOURCE_NAME,
    unique_keys=("domain",),
    is_graphql=False,
):
    data_type: str = Field()

    description: str = Field(default="")

    domain: str = Field()

    frequency: str = Field()

    last_run_at: datetime | None = Field(default=None)

    last_run_error: str | None = Field(default=None)

    last_run_status: DatasetRunStatus | None = Field(default=None)

    name: str = Field()
