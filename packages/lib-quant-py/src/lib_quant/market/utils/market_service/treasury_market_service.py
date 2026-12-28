from lib_quant.market.constants import (
    MarketSourceName,
    PayloadFormat,
)
from lib_quant.market.models.dataset.dataset import Dataset
from lib_quant.market.models.dataset.treasury_dataset import TreasuryDataset
from lib_quant.market.models.endpoint.endpoint import Endpoint
from lib_quant.market.models.market_source.market_source import MarketSource
from lib_quant.market.models.transport.fred_transport import (
    FRED_TREASURY_SERIES,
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

OPENBB_TREASURY_URL = (
    OPENBB_URL_PREFIX + "fixedincome.government.treasury_rates?provider=federal_reserve&latest=1"
)


def _default_treasury_sources() -> list[MarketSource]:
    return [
        MarketSource(
            name=MarketSourceName.OPENBB,
            endpoints=[Endpoint(url=OPENBB_TREASURY_URL, format_hint=PayloadFormat.JSON)],
        ),
        MarketSource(
            name=MarketSourceName.FRED,
            endpoints=[
                Endpoint(url=f"{FRED_URL_PREFIX}{symbol}", format_hint=PayloadFormat.JSON)
                for symbol in FRED_TREASURY_SERIES.values()
            ],
        ),
        derivative_logic_source(DerivativeLogicSection.TREASURY),
        derivative_logic_scraped_source(),
    ]


class TreasuryMarketService(TimeSeriesDataService):
    dataset: Dataset = Field(default_factory=TreasuryDataset)
    sources: list[MarketSource] = Field(default_factory=_default_treasury_sources)
