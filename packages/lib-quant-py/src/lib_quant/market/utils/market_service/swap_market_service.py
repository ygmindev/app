from lib_quant.market.constants import (
    MarketSourceName,
    PayloadFormat,
)
from lib_quant.market.models.dataset.dataset import Dataset
from lib_quant.market.models.dataset.swap_dataset import SwapDataset
from lib_quant.market.models.endpoint.endpoint import Endpoint
from lib_quant.market.models.market_source.market_source import MarketSource
from lib_quant.market.models.transport.openbb_transport import OPENBB_URL_PREFIX
from lib_quant.market.utils.data_service.time_series_data_service import TimeSeriesDataService
from lib_quant.market.utils.market_service.derivative_logic_source import (
    DerivativeLogicSection,
    derivative_logic_scraped_source,
    derivative_logic_source,
)
from lib_shared.core.utils.field.field import Field

OPENBB_OIS_URL = OPENBB_URL_PREFIX + "cftc.ois_curve?provider=cftc"


def _default_swap_sources() -> list[MarketSource]:
    return [
        MarketSource(
            name=MarketSourceName.OPENBB,
            endpoints=[Endpoint(url=OPENBB_OIS_URL, format_hint=PayloadFormat.JSON)],
        ),
        derivative_logic_source(DerivativeLogicSection.SWAP_ANNUAL),
        derivative_logic_scraped_source(),
    ]


class SwapMarketService(TimeSeriesDataService):
    """
    USD SOFR OIS par swap market service collecting from:
    1. OpenBB CFTC OIS curve (DTCC-derived, 1W-30Y)
    2. (FRED publishes no swap rates, so there is no second level here)
    3. Derivative Logic dashboard: annual (OIS) section, when published. Its 1-month
       Term SOFR swaps are a different product and are never used here
    4. The same dashboard, rendered in a browser and read by the LLM; its page also has
       an annual (OIS) table that the feed lacks
    """

    dataset: Dataset = Field(default_factory=SwapDataset)
    sources: list[MarketSource] = Field(default_factory=_default_swap_sources)
