from lib_shared.core.utils.base_model.base_model import BaseModel
from lib_shared.core.utils.field.field import Field
from service_job.core.constants import JobStatus


class JobResult(BaseModel):
    """Outcome of one job. `detail` ends up in public CI logs: no collected values or secrets."""

    status: JobStatus = Field()
    detail: str = Field(default="")
