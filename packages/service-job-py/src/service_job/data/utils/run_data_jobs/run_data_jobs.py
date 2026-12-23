import asyncio
import os
from collections.abc import Sequence
from datetime import UTC, datetime

from lib_config.database.database import database_config
from lib_model.market.market_collection_run.market_collection_run import MarketCollectionRun
from lib_model.market.market_data_point.market_data_point import MarketDataPoint
from lib_shared.core.utils.logger.logger import logger
from lib_shared.database.utils.database.database import Database
from service_job.data.constants import JobStatus
from service_job.data.models.data_job import DataJob
from service_job.data.models.data_job_result import DataJobResult

# Only what jobs write, so their database user needs no access to users or chats.
JOB_RESOURCES = [MarketCollectionRun, MarketDataPoint]


def _is_github_actions() -> bool:
    return os.environ.get("GITHUB_ACTIONS") == "true"


def _describe_error(exc: Exception) -> str:
    # CI logs are public, and driver errors can include cluster hostnames.
    return type(exc).__name__ if _is_github_actions() else repr(exc)


async def run_data_job(job: DataJob) -> DataJobResult:
    """Collect one dataset. Never raises, so one failure can't stop the other jobs."""
    try:
        service = job.service()
        try:
            collection = await service.collect()
        finally:
            await service.aclose()
        return DataJobResult.from_collection(
            job.name,
            collection,
            max_age_days=service.max_age_days,
            today=datetime.now(UTC).date(),
        )
    except Exception as exc:
        return DataJobResult(name=job.name, status=JobStatus.FAILED, detail=_describe_error(exc))


def _report(result: DataJobResult) -> None:
    logger.info("data_job name=%s status=%s %s", result.name, result.status, result.detail)
    if _is_github_actions() and result.status != JobStatus.OK:
        level = "error" if result.status == JobStatus.FAILED else "warning"
        print(f"::{level} title={result.name} {result.status}::{result.detail}", flush=True)


async def run_data_jobs(jobs: Sequence[DataJob]) -> bool:
    """
    Run `jobs` concurrently in one process, so services share the cached transport and a
    page several of them read is fetched once. True when no job failed.
    """
    try:
        async with Database(config=database_config.clone(resources=JOB_RESOURCES)):
            results = await asyncio.gather(*(run_data_job(job) for job in jobs))
    except Exception as exc:
        results = [
            DataJobResult(name="database", status=JobStatus.FAILED, detail=_describe_error(exc))
        ]
    for result in results:
        _report(result)
    return all(result.status != JobStatus.FAILED for result in results)
