from datetime import datetime

from lib_model.core.utils.database_entity.database_entity import DatabaseEntity
from lib_shared.core.utils.field.field import Field
from pymongo import DESCENDING, IndexModel

from .constants import JOB_RUN_RESOURCE_NAME


class JobRun(
    DatabaseEntity,
    name=JOB_RUN_RESOURCE_NAME,
    is_graphql=False,
):
    name: str = Field()

    status: str = Field()

    started_at: datetime = Field()

    finished_at: datetime | None = Field(default=None)

    duration_ms: int | None = Field(default=None)

    detail: str = Field(default="")

    trigger: str = Field(default="local")

    run_url: str | None = Field(default=None)

    class Settings:
        name = JOB_RUN_RESOURCE_NAME
        indexes = [
            IndexModel([("name", 1), ("started_at", DESCENDING)]),
        ]
