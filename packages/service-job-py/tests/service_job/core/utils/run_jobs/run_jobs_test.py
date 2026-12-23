import asyncio
import sys

import pytest
from service_job.core.constants import JobStatus
from service_job.core.models.job import Job
from service_job.core.models.job_result import JobResult
from service_job.core.utils.run_jobs import run_jobs

_ran: list[str] = []


class _Job(Job):
    status: JobStatus = JobStatus.OK

    async def run(self) -> JobResult:
        _ran.append(self.name)
        return JobResult(status=self.status)


class _BrokenJob(Job):
    async def run(self) -> JobResult:
        raise RuntimeError("cluster0.example.mongodb.net refused")


def test_one_failure_does_not_stop_other_jobs() -> None:
    _ran.clear()
    assert not asyncio.run(run_jobs([_BrokenJob(name="broken"), _Job(name="healthy")]))
    assert _ran == ["healthy"]


def test_degraded_jobs_do_not_fail_the_run() -> None:
    assert asyncio.run(run_jobs([_Job(name="partial", status=JobStatus.DEGRADED)]))


def test_error_messages_stay_out_of_ci_logs(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    asyncio.run(run_jobs([_BrokenJob(name="broken")]))
    assert capsys.readouterr().out == "::error title=broken failed::RuntimeError\n"


def test_ci_logs_safe_mongo_operation_failure(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    from pymongo.errors import OperationFailure

    class _AuthJob(Job):
        async def run(self) -> JobResult:
            raise OperationFailure(
                "Authentication failed.",
                18,
                {
                    "ok": 0,
                    "errmsg": "Authentication failed.",
                    "code": 18,
                    "codeName": "AuthenticationFailed",
                },
            )

    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    asyncio.run(run_jobs([_AuthJob(name="broken")]))
    out = capsys.readouterr().out
    assert out.startswith("::error title=broken failed::OperationFailure code=18")
    assert "AuthenticationFailed" in out
    assert "Authentication failed." in out


def test_ci_omits_sensitive_mongo_errmsg(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    from pymongo.errors import OperationFailure

    class _HostJob(Job):
        async def run(self) -> JobResult:
            raise OperationFailure(
                "failed",
                1,
                {
                    "ok": 0,
                    "errmsg": "failed to connect to cluster0.abc.mongodb.net",
                    "code": 1,
                    "codeName": "InternalError",
                },
            )

    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    asyncio.run(run_jobs([_HostJob(name="broken")]))
    assert (
        capsys.readouterr().out
        == "::error title=broken failed::OperationFailure code=1 InternalError\n"
    )


def test_database_failure_only_fails_jobs_that_need_it(monkeypatch: pytest.MonkeyPatch) -> None:
    class _Unreachable:
        def __init__(self, **_: object) -> None:
            raise ConnectionError

    monkeypatch.setattr(sys.modules[run_jobs.__module__], "Database", _Unreachable)
    _ran.clear()
    jobs = [_Job(name="stored", resources=(dict,)), _Job(name="standalone")]
    assert not asyncio.run(run_jobs(jobs))
    assert _ran == ["standalone"]


def test_records_job_run_lifecycle(monkeypatch: pytest.MonkeyPatch) -> None:
    created: list[object] = []
    updated: list[tuple[object, dict[str, object]]] = []

    class _CreateResult:
        def __init__(self, result: object) -> None:
            self.result = result

    class _FakeDb:
        def __init__(self, **_: object) -> None:
            pass

        async def __aenter__(self) -> "_FakeDb":
            return self

        async def __aexit__(self, *_: object) -> None:
            pass

        async def create(self, entity: object) -> _CreateResult:
            entity.id = "run-1"  # type: ignore[attr-defined]
            created.append(entity)
            return _CreateResult(entity)

        async def update_entity(self, entity: object, data: dict[str, object]) -> None:
            updated.append((entity, data))

    class _FakeJobRun:
        def __init__(self, **kwargs: object) -> None:
            self.id: str | None = None
            for k, v in kwargs.items():
                setattr(self, k, v)

    monkeypatch.setattr(sys.modules[run_jobs.__module__], "Database", _FakeDb)
    monkeypatch.setattr(sys.modules[run_jobs.__module__], "JobRun", _FakeJobRun)
    monkeypatch.setenv("GITHUB_EVENT_NAME", "schedule")
    monkeypatch.setenv("GITHUB_SERVER_URL", "https://github.com")
    monkeypatch.setenv("GITHUB_REPOSITORY", "ygmindev/app")
    monkeypatch.setenv("GITHUB_RUN_ID", "42")

    assert asyncio.run(run_jobs([_Job(name="treasury", resources=(dict,))]))
    assert len(created) == 1
    assert created[0].status == "running"  # type: ignore[attr-defined]
    assert created[0].trigger == "schedule"  # type: ignore[attr-defined]
    assert created[0].run_url == "https://github.com/ygmindev/app/actions/runs/42"  # type: ignore[attr-defined]
    assert len(updated) == 1
    assert updated[0][0] is created[0]
    assert updated[0][1]["status"] == "ok"
    assert isinstance(updated[0][1]["duration_ms"], int)
