from collections.abc import Callable

from lib_quant.market import BaseDataService
from lib_shared.core.utils.base_model.base_model import BaseModel
from lib_shared.core.utils.field.field import Field
from service_job.data.constants import JobCadence


class DataJob(BaseModel):
    """
    One dataset to collect on a schedule.

    `service` is a class or factory, not an instance: it is called inside the runner's `Database`
    context, which is where `BaseDataService` picks up its `database`.
    """

    name: str = Field()
    cadence: JobCadence = Field()
    service: Callable[[], BaseDataService] = Field()
