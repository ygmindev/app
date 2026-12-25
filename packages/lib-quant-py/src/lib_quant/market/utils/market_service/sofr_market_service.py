from lib_quant.market.constants import (
    MarketSourceName,
    PayloadFormat,
)
from lib_quant.market.models.dataset.dataset import Dataset
from lib_quant.market.models.dataset.sofr_dataset import SofrDataset
from lib_quant.market.models.market_source.market_source import MarketSource
from lib_quant.market.models.transport.fred_transport import (
    FRED_SOFR_SERIES,
    FRED_URL_PREFIX,
)
from lib_quant.market.models.transport.openbb_transport import OPENBB_URL_PREFIX
from lib_quant.market.utils.data_service.base_data_service import BaseDataService
from lib_quant.market.utils.market_service.derivative_logic_source import (
    derivative_logic_source,
)
from lib_shared.core.utils.field.field import Field

OPENBB_SOFR_URL = OPENBB_URL_PREFIX + "fixedincome.rate.sofr?provider=federal_reserve&latest=1"


def _default_sofr_sources() -> list[MarketSource]:
    return [
        MarketSource(
            name=MarketSourceName.OPENBB,
            url=OPENBB_SOFR_URL,
            format_hint=PayloadFormat.JSON,
        ),
        *[
            MarketSource(
                name=MarketSourceName.FRED,
                url=f"{FRED_URL_PREFIX}{symbol}",
                format_hint=PayloadFormat.JSON,
            )
            for symbol in FRED_SOFR_SERIES.values()
        ],
        derivative_logic_source(),
    ]


class SofrMarketService(BaseDataService):
    """
    SOFR market service collecting fixings from three ranked sources:
    1. OpenBB (Federal Reserve): overnight rate
    2. FRED: overnight rate and the 30/90/180-day compounded averages
    3. Derivative Logic dashboard (scraped): overnight, 30-day average and Term SOFR
    """

    spec: Dataset = Field(default_factory=SofrDataset)
    sources: list[MarketSource] = Field(default_factory=_default_sofr_sources)
