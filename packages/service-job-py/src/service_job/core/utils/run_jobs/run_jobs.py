import asyncio
import os
from collections.abc import Sequence

from lib_config.database.database import database_config
from lib_shared.core.utils.logger.logger import logger
from lib_shared.database.utils.database.database import Database
from service_job.core.constants import JobStatus
from service_job.core.models.job import Job
from service_job.core.models.job_result import JobResult


def _is_github_actions() -> bool:
    return os.environ.get("GITHUB_ACTIONS") == "true"


def _failure(exc: Exception) -> JobResult:
    # CI logs are public, and driver errors can include cluster hostnames.
    detail = type(exc).__name__ if _is_github_actions() else repr(exc)
    return JobResult(status=JobStatus.FAILED, detail=detail)


async def _run_job(job: Job) -> JobResult:
    try:
        return await job.run()
    except Exception as exc:
        return _failure(exc)


async def _run_all(jobs: Sequence[Job]) -> list[JobResult]:
    return list(await asyncio.gather(*(_run_job(job) for job in jobs)))


async def _run_with_database(jobs: Sequence[Job]) -> list[JobResult]:
    if not jobs:
        return []
    resources = list(dict.fromkeys(resource for job in jobs for resource in job.resources))
    try:
        async with Database(config=database_config.clone(resources=resources)):
            return await _run_all(jobs)
    except Exception as exc:
        return [_failure(exc) for _ in jobs]


def _report(job: Job, result: JobResult) -> None:
    logger.info("job name=%s status=%s %s", job.name, result.status, result.detail)
    if _is_github_actions() and result.status != JobStatus.OK:
        level = "error" if result.status == JobStatus.FAILED else "warning"
        print(f"::{level} title={job.name} {result.status}::{result.detail}", flush=True)


async def run_jobs(jobs: Sequence[Job]) -> bool:
    """
    Run `jobs` concurrently in one process, so they can share caches and one database
    connection. A failing job never stops the others. True when no job failed.
    """
    stored = [job for job in jobs if job.resources]
    standalone = [job for job in jobs if not job.resources]
    stored_results, standalone_results = await asyncio.gather(
        _run_with_database(stored), _run_all(standalone)
    )
    results = [*stored_results, *standalone_results]
    for job, result in zip([*stored, *standalone], results, strict=True):
        _report(job, result)
    return all(result.status != JobStatus.FAILED for result in results)
