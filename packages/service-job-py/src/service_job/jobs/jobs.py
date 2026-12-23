from collections.abc import Sequence

from lib_quant.market import (
    SofrMarketService,
    SwapMarketService,
    TreasuryMarketService,
)
from service_job.core.models.job import Job
from service_job.data.models.data_job import DataJob

# What each job does. When it runs is set in `packages/lib-config-js/src/jobs/jobs.ts`.
JOBS: tuple[Job, ...] = (
    DataJob(name="treasury", service=TreasuryMarketService),
    DataJob(name="sofr", service=SofrMarketService),
    DataJob(name="swap", service=SwapMarketService),
)


def select_jobs(names: Sequence[str]) -> list[Job]:
    by_name = {job.name: job for job in JOBS}
    unknown = [name for name in names if name not in by_name]
    if unknown:
        raise ValueError(f"unknown jobs: {', '.join(unknown)} (available: {', '.join(by_name)})")
    return [by_name[name] for name in dict.fromkeys(names)]
