from lib_quant.market.constants import (
    MarketSourceName,
    PayloadFormat,
)
from lib_quant.market.models.dataset.dataset import Dataset
from lib_quant.market.models.dataset.sofr_dataset import SofrDataset
from lib_quant.market.models.endpoint.endpoint import Endpoint
from lib_quant.market.models.market_source.market_source import MarketSource
from lib_quant.market.models.transport.fred_transport import (
    FRED_SOFR_SERIES,
    FRED_URL_PREFIX,
)
from lib_quant.market.models.transport.openbb_transport import OPENBB_URL_PREFIX
from lib_quant.market.utils.data_service.time_series_data_service import TimeSeriesDataService
from lib_quant.market.utils.market_service.derivative_logic_source import (
    DerivativeLogicSection,
    derivative_logic_scraped_source,
    derivative_logic_source,
)
from lib_shared.core.utils.field.field import Field

OPENBB_SOFR_URL = OPENBB_URL_PREFIX + "fixedincome.rate.sofr?provider=federal_reserve&latest=1"


def _default_sofr_sources() -> list[MarketSource]:
    return [
        MarketSource(
            name=MarketSourceName.OPENBB,
            endpoints=[Endpoint(url=OPENBB_SOFR_URL, format_hint=PayloadFormat.JSON)],
        ),
        MarketSource(
            name=MarketSourceName.FRED,
            endpoints=[
                Endpoint(url=f"{FRED_URL_PREFIX}{symbol}", format_hint=PayloadFormat.JSON)
                for symbol in FRED_SOFR_SERIES.values()
            ],
        ),
        derivative_logic_source(DerivativeLogicSection.SHORT_TERM),
        derivative_logic_scraped_source(),
    ]


class SofrMarketService(TimeSeriesDataService):
    """
    SOFR market service collecting fixings from four ranked sources:
    1. OpenBB (Federal Reserve): overnight rate
    2. FRED: overnight rate and the 30/90/180-day compounded averages
    3. Derivative Logic dashboard: overnight, 30-day average and Term SOFR
    4. The same dashboard, rendered in a browser and read by the LLM
    """

    dataset: Dataset = Field(default_factory=SofrDataset)
    sources: list[MarketSource] = Field(default_factory=_default_sofr_sources)
