import asyncio
from datetime import UTC, date, datetime, timedelta

import pytest
from lib_quant.market import (
    BaseDataService,
    MarketCollection,
    MarketRecord,
    SourceCollection,
    TreasuryMarketService,
    TreasuryMarketSpec,
)
from service_job.__main__ import main
from service_job.data.constants import JobCadence, JobStatus
from service_job.data.data_jobs import DATA_JOBS, select_data_jobs
from service_job.data.models.data_job import DataJob
from service_job.data.models.data_job_result import DataJobResult
from service_job.data.utils.run_data_jobs import run_data_job

_TODAY = date(2026, 12, 22)


def _collection(*sources: dict[str, date]) -> MarketCollection:
    return MarketCollection(
        spec=TreasuryMarketSpec(target_keys=["2Y", "10Y"]),
        sources=[
            SourceCollection(
                domain="TREASURY",
                source=f"source_{rank}",
                rank=rank,
                records=[MarketRecord(record_key=k, as_of_date=v) for k, v in records.items()],
            )
            for rank, records in enumerate(sources, start=1)
        ],
    )


@pytest.mark.parametrize(
    ("sources", "status"),
    [
        ([{"2Y": _TODAY, "10Y": _TODAY}], JobStatus.OK),
        # one source filling another's gap is not a problem
        ([{"2Y": _TODAY}, {"10Y": _TODAY}, {}], JobStatus.OK),
        ([{"2Y": _TODAY}], JobStatus.DEGRADED),
        ([{"2Y": _TODAY, "10Y": _TODAY - timedelta(days=8)}], JobStatus.DEGRADED),
        ([{"2Y": _TODAY - timedelta(days=8)}], JobStatus.FAILED),
        ([{}, {}], JobStatus.FAILED),
        ([], JobStatus.FAILED),
    ],
)
def test_result_status(sources: list[dict[str, date]], status: JobStatus) -> None:
    result = DataJobResult.from_collection(
        "treasury", _collection(*sources), max_age_days=7, today=_TODAY
    )
    assert result.status == status


class _HealthyService(TreasuryMarketService):
    async def collect(self) -> MarketCollection:
        today = datetime.now(UTC).date()
        return _collection({"2Y": today, "10Y": today})


class _BrokenService(TreasuryMarketService):
    async def collect(self) -> MarketCollection:
        raise RuntimeError("cluster0.example.mongodb.net refused")


def _run(*services: type[BaseDataService]) -> list[DataJobResult]:
    async def _gather() -> list[DataJobResult]:
        jobs = [DataJob(name=s.__name__, cadence=JobCadence.DAILY, service=s) for s in services]
        return list(await asyncio.gather(*(run_data_job(job) for job in jobs)))

    return asyncio.run(_gather())


def test_one_failure_does_not_stop_other_jobs() -> None:
    broken, healthy = _run(_BrokenService, _HealthyService)
    assert broken.status == JobStatus.FAILED
    assert healthy.status == JobStatus.OK


def test_error_messages_stay_out_of_ci_logs(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    assert _run(_BrokenService)[0].detail == "RuntimeError"


def test_select_data_jobs() -> None:
    names = [job.name for job in DATA_JOBS]
    assert len(names) == len(set(names))
    assert [job.name for job in select_data_jobs(["sofr", "sofr"])] == ["sofr"]
    assert select_data_jobs(cadence=JobCadence.DAILY)
    with pytest.raises(ValueError, match="unknown jobs: nope"):
        select_data_jobs(["nope"])


@pytest.mark.parametrize("argv", [[], ["--jobs=nope"], ["--jobs=,"], ["--cadence=hourly"]])
def test_cli_rejects_invalid_selection(argv: list[str]) -> None:
    with pytest.raises(SystemExit) as error:
        main(argv)
    assert error.value.code == 2
