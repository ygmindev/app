import asyncio
from datetime import UTC, date, datetime, timedelta

import pytest
from lib_quant.market import (
    MarketCollection,
    MarketRecord,
    SourceCollection,
    TreasuryMarketService,
    TreasuryMarketSpec,
)
from service_job.core.constants import JobStatus
from service_job.data.models.data_job import DataJob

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
def test_grade(sources: list[dict[str, date]], status: JobStatus) -> None:
    result = DataJob.grade(_collection(*sources), max_age_days=7, today=_TODAY)
    assert result.status == status


def test_run_collects_and_grades() -> None:
    class _Service(TreasuryMarketService):
        async def collect(self) -> MarketCollection:
            today = datetime.now(UTC).date()
            return _collection({"2Y": today, "10Y": today})

    result = asyncio.run(DataJob(name="treasury", service=_Service).run())
    assert result.status == JobStatus.OK
