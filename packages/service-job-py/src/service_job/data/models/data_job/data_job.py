from collections.abc import Callable
from datetime import UTC, date, datetime, timedelta
from typing import Any

from lib_model.market.market_collection_run.market_collection_run import MarketCollectionRun
from lib_model.market.market_data_point.market_data_point import MarketDataPoint
from lib_quant.market import BaseDataService, MarketCollection
from lib_shared.core.utils.field.field import Field
from service_job.core.constants import JobStatus
from service_job.core.models.job import Job
from service_job.core.models.job_result import JobResult


class DataJob(Job):
    """
    Collects and stores one dataset.

    `service` is a class or factory, not an instance: it is called inside the runner's `Database`
    context, which is where `BaseDataService` picks up its `database`.
    """

    service: Callable[[], BaseDataService] = Field()
    resources: tuple[type[Any], ...] = Field(default=(MarketCollectionRun, MarketDataPoint))

    async def run(self) -> JobResult:
        service = self.service()
        try:
            collection = await service.collect()
        finally:
            await service.aclose()
        return self.grade(
            collection,
            max_age_days=service.max_age_days,
            today=datetime.now(UTC).date(),
        )

    @staticmethod
    def grade(collection: MarketCollection, *, max_age_days: int, today: date) -> JobResult:
        """
        Judge a collection across all its sources: `collect()` records source failures
        instead of raising, so an empty or outdated run has to be detected here.
        """
        dated = [
            (record.record_key, record.as_of_date)
            for source in collection.sources
            for record in source.records
            if record.as_of_date is not None
        ]
        if not dated:
            return JobResult(status=JobStatus.FAILED, detail="no source returned records")

        newest = max(as_of for _, as_of in dated)
        oldest_kept = today - timedelta(days=max_age_days)
        if newest < oldest_kept:
            return JobResult(
                status=JobStatus.FAILED,
                detail=f"newest data is from {newest}, over {max_age_days} days old",
            )

        current = {key for key, as_of in dated if as_of >= oldest_kept}
        missing = [key for key in collection.spec.target_keys if key not in current]
        if missing:
            return JobResult(
                status=JobStatus.DEGRADED,
                detail=f"no current data from any source for: {', '.join(missing)}",
            )
        return JobResult(status=JobStatus.OK, detail=f"{len(current)} keys, newest {newest}")
