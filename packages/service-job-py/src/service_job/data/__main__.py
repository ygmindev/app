import argparse
import asyncio
import os
import sys
from collections.abc import Callable
from datetime import UTC, date, datetime, timedelta
from typing import Any

from lib_config.database.database import database_config
from lib_model.market.market_collection_run.market_collection_run import MarketCollectionRun
from lib_model.market.market_data_point.market_data_point import MarketDataPoint
from lib_quant.market import (
    BaseDataService,
    MarketCollection,
    SofrMarketService,
    SwapMarketService,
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


async def _collect(name: str) -> None:
    config = database_config.clone(resources=[MarketCollectionRun, MarketDataPoint])
    async with Database(config=config):
        service = SERVICES[name]()
        try:
            collection = await service.collect()
        finally:
            await service.aclose()

    today = datetime.now(UTC).date()
    missing = _check(collection, today=today)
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


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="service_job.data",
        description="Run a market data collection job.",
    )
    parser.add_argument(
        "--service",
        required=True,
        choices=sorted(SERVICES),
        help="market data service to collect",
    )
    args = parser.parse_args(argv)
    try:
        asyncio.run(_collect(args.service))
    except Exception as exc:
        logger.error("job %s failed: %s", args.service, _failure_detail(exc))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
