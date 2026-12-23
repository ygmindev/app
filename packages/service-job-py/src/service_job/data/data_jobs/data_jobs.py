from collections.abc import Sequence

from lib_quant.market import (
    SofrMarketService,
    SwapMarketService,
    TreasuryMarketService,
)
from service_job.data.constants import JobCadence
from service_job.data.models.data_job import DataJob

# To onboard a dataset, add its `BaseDataService` here.
DATA_JOBS: tuple[DataJob, ...] = (
    DataJob(name="treasury", cadence=JobCadence.DAILY, service=TreasuryMarketService),
    DataJob(name="sofr", cadence=JobCadence.DAILY, service=SofrMarketService),
    DataJob(name="swap", cadence=JobCadence.DAILY, service=SwapMarketService),
)


def select_data_jobs(
    names: Sequence[str] | None = None,
    *,
    cadence: str | None = None,
) -> list[DataJob]:
    """The jobs called `names`, or else every job on `cadence`."""
    if not names:
        return [job for job in DATA_JOBS if job.cadence == cadence]
    by_name = {job.name: job for job in DATA_JOBS}
    unknown = [name for name in names if name not in by_name]
    if unknown:
        raise ValueError(f"unknown jobs: {', '.join(unknown)} (available: {', '.join(by_name)})")
    return [by_name[name] for name in dict.fromkeys(names)]
