import asyncio
import os
import sys
from collections.abc import Callable
from datetime import UTC, date, datetime, timedelta
from typing import Any

from lib_config.database.database import database_config
from lib_model.market.market_collection_run.market_collection_run import MarketCollectionRun
from lib_model.market.market_data_point.market_data_point import MarketDataPoint
from lib_model.market.market_dataset.constants import DatasetRunStatus
from lib_model.market.market_dataset.market_dataset import MarketDataset
from lib_quant.market import (
    BaseDataService,
    MarketCollection,
    SofrMarketService,
    SwapMarketService,
    TableDataService,
    TimeSeriesDataService,
    TreasuryMarketService,
)
from lib_shared.core.utils.logger.logger import logger
from lib_shared.database.utils.database.database import Database

SERVICES: dict[str, Callable[[], BaseDataService[Any]]] = {
    "treasury": TreasuryMarketService,
    "sofr": SofrMarketService,
    "swap": SwapMarketService,
}


class DataError(Exception): ...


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
        raise DataError("no source returned records")

    newest = max(as_of for _, as_of in dated)
    oldest_kept = today - timedelta(days=max_age_days)
    if newest < oldest_kept:
        raise DataError(f"newest data is from {newest}, over {max_age_days} days old")

    current = {key for key, as_of in dated if as_of >= oldest_kept}
    return [key for key in collection.dataset.target_keys if key not in current]


async def _collect(name: str, database: Database) -> None:
    service = SERVICES[name]()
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
                error=_failure_detail(exc),
            ),
            {},
            MarketDataset,
            index_field="domain",
        )
        raise

    if missing:
        # partial data still counts as a success, the gap is only flagged
        message = f"no current data from any source for: {', '.join(missing)}"
        logger.warn("job %s: %s", name, message)
        if os.environ.get("GITHUB_ACTIONS") == "true":
            print(f"::warning title={name}::{message}", flush=True)


def _failure_detail(exc: Exception) -> str:
    if isinstance(exc, DataError):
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


async def _run() -> list[str]:
    config = database_config.clone(resources=[MarketCollectionRun, MarketDataPoint, MarketDataset])
    failed: list[str] = []
    async with Database(config=config) as database:
        for name in SERVICES:
            try:
                await _collect(name, database)
            except Exception as exc:
                logger.error("job %s failed: %s", name, _failure_detail(exc))
                failed.append(name)
    return failed


def main(argv: list[str] | None = None) -> int:
    if argv:
        raise SystemExit(f"usage: service_job.data (no arguments); got {argv!r}")
    return 1 if asyncio.run(_run()) else 0


if __name__ == "__main__":
    sys.exit(main())
