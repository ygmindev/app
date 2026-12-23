import argparse
import asyncio
import os
import sys
from collections.abc import Sequence
from datetime import UTC, datetime

from lib_config.database.database import database_config
from lib_model.orchestrator.job_run import JobRun
from lib_shared.core.utils.logger.logger import logger
from lib_shared.database.utils.database.database import Database
from service_job.core.constants import JobStatus
from service_job.core.models.job import Job
from service_job.core.models.job_result import JobResult
from service_job.jobs import select_jobs


def _is_github_actions() -> bool:
    return os.environ.get("GITHUB_ACTIONS") == "true"


def _trigger() -> str:
    event = os.environ.get("GITHUB_EVENT_NAME")
    if event == "schedule":
        return "schedule"
    if event == "workflow_dispatch":
        return "manual"
    return "local"


def _run_url() -> str | None:
    server = os.environ.get("GITHUB_SERVER_URL")
    repo = os.environ.get("GITHUB_REPOSITORY")
    run_id = os.environ.get("GITHUB_RUN_ID")
    if server and repo and run_id:
        return f"{server}/{repo}/actions/runs/{run_id}"
    return None


def _is_safe_ci_message(message: str) -> bool:
    # Driver errors can embed connection strings or Atlas hostnames.
    lowered = message.lower()
    return not any(token in lowered for token in ("@", "mongodb://", "mongodb+srv://", ".mongodb."))


def _failure_detail(exc: Exception) -> str:
    if not _is_github_actions():
        return repr(exc)
    # CI logs are public: keep the type, plus Mongo's code/codeName/errmsg when safe.
    parts = [type(exc).__name__]
    code = getattr(exc, "code", None)
    if isinstance(code, int):
        parts.append(f"code={code}")
    details = getattr(exc, "details", None)
    if isinstance(details, dict):
        code_name = details.get("codeName")
        if isinstance(code_name, str) and code_name:
            parts.append(code_name)
        errmsg = details.get("errmsg")
        if isinstance(errmsg, str) and errmsg and _is_safe_ci_message(errmsg):
            parts.append(errmsg)
    return " ".join(parts)


def _failure(exc: Exception) -> JobResult:
    return JobResult(status=JobStatus.FAILED, detail=_failure_detail(exc))


async def _start_record(db: Database | None, name: str, started_at: datetime) -> JobRun | None:
    if db is None:
        return None
    try:
        record = JobRun(
            name=name,
            status="running",
            started_at=started_at,
            trigger=_trigger(),
            run_url=_run_url(),
        )
        created = await db.create(record)
        return created.result
    except Exception as exc:
        logger.error("job name=%s run not recorded: %s", name, _failure_detail(exc))
        return None


async def _finish_record(
    db: Database | None,
    record: JobRun | None,
    result: JobResult,
    started_at: datetime,
) -> None:
    if db is None or record is None:
        return
    try:
        finished_at = datetime.now(UTC)
        duration_ms = int((finished_at - started_at).total_seconds() * 1000)
        await db.update_entity(
            record,
            {
                "status": str(result.status),
                "finished_at": finished_at,
                "duration_ms": duration_ms,
                "detail": result.detail,
            },
        )
    except Exception as exc:
        logger.error("job name=%s result not recorded: %s", record.name, _failure_detail(exc))


async def _run_job(job: Job, db: Database | None = None) -> JobResult:
    started_at = datetime.now(UTC)
    record = await _start_record(db, job.name, started_at)
    try:
        result = await job.run()
    except Exception as exc:
        result = _failure(exc)
    await _finish_record(db, record, result, started_at)
    return result


async def _run_all(jobs: Sequence[Job], db: Database | None = None) -> list[JobResult]:
    return list(await asyncio.gather(*(_run_job(job, db) for job in jobs)))


async def _run_with_database(jobs: Sequence[Job]) -> list[JobResult]:
    if not jobs:
        return []
    resources = list(
        dict.fromkeys([JobRun, *(resource for job in jobs for resource in job.resources)])
    )
    try:
        async with Database(config=database_config.clone(resources=resources)) as db:
            return await _run_all(jobs, db)
    except Exception as exc:
        return [_failure(exc) for _ in jobs]


def _report(job: Job, result: JobResult) -> None:
    logger.info("job name=%s status=%s %s", job.name, result.status, result.detail)
    if _is_github_actions() and result.status != JobStatus.OK:
        level = "error" if result.status == JobStatus.FAILED else "warning"
        print(f"::{level} title={job.name} {result.status}::{result.detail}", flush=True)


async def run_jobs(jobs: Sequence[Job]) -> bool:
    stored = [job for job in jobs if job.resources]
    standalone = [job for job in jobs if not job.resources]
    stored_results, standalone_results = await asyncio.gather(
        _run_with_database(stored), _run_all(standalone)
    )
    results = [*stored_results, *standalone_results]
    for job, result in zip([*stored, *standalone], results, strict=True):
        _report(job, result)
    return all(result.status != JobStatus.FAILED for result in results)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="service_job", description="Run registered jobs.")
    parser.add_argument("--jobs", required=True, help="comma-separated job names")
    args = parser.parse_args(argv)

    names = [name.strip() for name in args.jobs.split(",") if name.strip()]
    if not names:
        parser.error("--jobs needs at least one job name")
    try:
        jobs = select_jobs(names)
    except ValueError as exc:
        parser.error(str(exc))
    return 0 if asyncio.run(run_jobs(jobs)) else 1


if __name__ == "__main__":
    sys.exit(main())
