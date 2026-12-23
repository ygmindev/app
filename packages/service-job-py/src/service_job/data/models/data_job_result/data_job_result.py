from datetime import date, timedelta
from typing import Self

from lib_quant.market import MarketCollection
from lib_shared.core.utils.base_model.base_model import BaseModel
from lib_shared.core.utils.field.field import Field
from service_job.data.constants import JobStatus


class DataJobResult(BaseModel):
    """
    Outcome of one job. `detail` ends up in public CI logs, so it holds counts, keys and
    dates, never collected values.
    """

    name: str = Field()
    status: JobStatus = Field()
    detail: str = Field(default="")

    @classmethod
    def from_collection(
        cls,
        name: str,
        collection: MarketCollection,
        *,
        max_age_days: int,
        today: date,
    ) -> Self:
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
            return cls(name=name, status=JobStatus.FAILED, detail="no source returned records")

        newest = max(as_of for _, as_of in dated)
        oldest_kept = today - timedelta(days=max_age_days)
        if newest < oldest_kept:
            return cls(
                name=name,
                status=JobStatus.FAILED,
                detail=f"newest data is from {newest}, over {max_age_days} days old",
            )

        current = {key for key, as_of in dated if as_of >= oldest_kept}
        missing = [key for key in collection.spec.target_keys if key not in current]
        if missing:
            return cls(
                name=name,
                status=JobStatus.DEGRADED,
                detail=f"no current data from any source for: {', '.join(missing)}",
            )
        return cls(name=name, status=JobStatus.OK, detail=f"{len(current)} keys, newest {newest}")
