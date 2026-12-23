from typing import Any

from lib_shared.core.utils.base_model.base_model import BaseModel
from lib_shared.core.utils.field.field import Field
from service_job.core.models.job_result import JobResult


class Job(BaseModel):
    """
    Anything that can run on a schedule: subclass it and implement `run`.

    When it runs is configured in `packages/lib-config-js/src/jobs/jobs.ts`, by `name`. Jobs with
    `resources` (database entities) run inside a `Database` limited to those entities.
    """

    name: str = Field()
    resources: tuple[type[Any], ...] = Field(default=())

    async def run(self) -> JobResult:
        raise NotImplementedError
