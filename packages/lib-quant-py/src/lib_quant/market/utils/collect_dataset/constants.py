from collections.abc import Callable
from typing import Any

from ..data_service import BaseDataService
from ..market_service import SofrMarketService, SwapMarketService, TreasuryMarketService

# keep in sync with DATASET_NAME in lib-model-js
DATASET_SERVICES: dict[str, Callable[[], BaseDataService[Any]]] = {
    "treasury": TreasuryMarketService,
    "sofr": SofrMarketService,
    "swap": SwapMarketService,
}
