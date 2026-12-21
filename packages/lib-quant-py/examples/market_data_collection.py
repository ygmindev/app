import asyncio

from lib_config.database.database import database_config
from lib_quant.market import (
    SofrMarketService,
    SwapMarketService,
    TreasuryMarketService,
)
from lib_shared.core.utils.logger.logger import logger
from lib_shared.database.utils.database.database import Database


async def main() -> None:
    async with Database(config=database_config):
        services = [
            TreasuryMarketService(),
            SofrMarketService(),
            SwapMarketService(),
        ]
        try:
            await asyncio.gather(*(service.collect() for service in services))
            for service in services:
                latest = await service.at()
                logger.info("latest %s data:\n%s", service.domain, latest.to_dataframe())
        finally:
            await asyncio.gather(*(service.aclose() for service in services))


if __name__ == "__main__":
    asyncio.run(main())
