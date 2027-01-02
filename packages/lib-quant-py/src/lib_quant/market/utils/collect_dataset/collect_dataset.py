import asyncio
from datetime import UTC, date, datetime, timedelta
from typing import Any

from lib_config.database.database import database_config
from lib_model.market.market_collection_run.market_collection_run import MarketCollectionRun
from lib_model.market.market_data_point.market_data_point import MarketDataPoint
from lib_model.market.market_dataset.constants import DatasetRunStatus
from lib_model.market.market_dataset.market_dataset import MarketDataset
from lib_shared.core.utils.logger.logger import logger
from lib_shared.database.utils.database.database import Database

from ...models.collection import MarketCollection
from ..data_service import BaseDataService, TableDataService, TimeSeriesDataService
from .constants import DATASET_SERVICES


class DatasetError(Exception): ...


def _service_data_type(service: BaseDataService[Any]) -> str:
    if isinstance(service, TimeSeriesDataService):
        return "TIME_SERIES"
    if isinstance(service, TableDataService):
        return "TABLE"
    return "UNKNOWN"


def _dataset_record(
    name: str,
    service: BaseDataService[Any],
    *,
    status: DatasetRunStatus | None = None,
    ran_at: datetime | None = None,
    error: str | None = None,
) -> MarketDataset:
    dataset = service.dataset
    return MarketDataset(
        data_type=_service_data_type(service),
        description=dataset.description,
        domain=str(dataset.domain),
        frequency=str(dataset.frequency),
        last_run_at=ran_at,
        last_run_error=error,
        last_run_status=status,
        name=name,
    )


def _check(collection: MarketCollection, *, today: date) -> list[str]:
    max_age_days = collection.dataset.max_age_days
    dated = [
        (record.record_key, record.as_of_date)
        for source in collection.sources
        for record in source.records
        if record.as_of_date is not None
    ]
    if not dated:
        raise DatasetError("no source returned records")

    newest = max(as_of for _, as_of in dated)
    oldest_kept = today - timedelta(days=max_age_days)
    if newest < oldest_kept:
        raise DatasetError(f"newest data is from {newest}, over {max_age_days} days old")

    current = {key for key, as_of in dated if as_of >= oldest_kept}
    return [key for key in collection.dataset.target_keys if key not in current]


async def _collect(name: str, database: Database) -> None:
    service = DATASET_SERVICES[name]()
    try:
        try:
            collection = await service.collect()
        finally:
            await service.aclose()

        now = datetime.now(UTC)
        missing = _check(collection, today=now.date())
        await database.upsert(
            _dataset_record(name, service, status=DatasetRunStatus.SUCCESS, ran_at=now),
            {},
            MarketDataset,
            index_field="domain",
        )
    except Exception as exc:
        await database.upsert(
            _dataset_record(
                name,
                service,
                status=DatasetRunStatus.FAILURE,
                ran_at=datetime.now(UTC),
                error=failure_detail(exc),
            ),
            {},
            MarketDataset,
            index_field="domain",
        )
        raise

    if missing:
        message = f"no current data from any source for: {', '.join(missing)}"
        logger.warn("dataset %s: %s", name, message)


def failure_detail(exc: Exception) -> str:
    if isinstance(exc, DatasetError):
        return str(exc)
    code = getattr(exc, "code", None)
    details = getattr(exc, "details", None)
    code_name = details.get("codeName") if isinstance(details, dict) else None
    parts = [type(exc).__name__]
    if isinstance(code, int):
        parts.append(f"code={code}")
    if isinstance(code_name, str) and code_name:
        parts.append(code_name)
    return " ".join(parts)


# beanie binds the models to one client at a time, and closing a client ends it for every
# other dataset in the process: so the datasets in a process take turns
_DATABASE_LOCK = asyncio.Lock()


async def collect_dataset(name: str) -> None:
    """Collects one dataset. A failure is logged, recorded on the dataset, and raised."""
    config = database_config.clone(resources=[MarketCollectionRun, MarketDataPoint, MarketDataset])
    async with _DATABASE_LOCK, Database(config=config) as database:
        try:
            await _collect(name, database)
        except Exception as exc:
            logger.error("dataset %s failed: %s", name, failure_detail(exc))
            raise
