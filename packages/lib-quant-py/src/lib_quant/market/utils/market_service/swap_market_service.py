from lib_quant.market.constants import (
    MarketSourceName,
    PayloadFormat,
)
from lib_quant.market.models.data_spec.base_data_spec import BaseDataSpec
from lib_quant.market.models.data_spec.swap_market_spec import SwapMarketSpec
from lib_quant.market.models.market_source.market_source import MarketSource
from lib_quant.market.models.transport.openbb_transport import OPENBB_URL_PREFIX
from lib_quant.market.utils.data_service.base_data_service import BaseDataService
from lib_quant.market.utils.market_service.derivative_logic_source import (
    derivative_logic_source,
)
from lib_shared.core.utils.field.field import Field

OPENBB_OIS_URL = OPENBB_URL_PREFIX + "cftc.ois_curve?provider=cftc"


def _default_swap_sources() -> list[MarketSource]:
    return [
        MarketSource(
            name=MarketSourceName.OPENBB,
            url=OPENBB_OIS_URL,
            format_hint=PayloadFormat.JSON,
        ),
        derivative_logic_source(),
    ]


class SwapMarketService(BaseDataService):
    """
    USD SOFR OIS par swap market service collecting from:
    1. OpenBB CFTC OIS curve (DTCC-derived, 1W-30Y)
    2. (FRED publishes no swap rates, so there is no second level here)
    3. Derivative Logic dashboard (scraped; same-day, 2Y-10Y)
    """

    spec: BaseDataSpec = Field(default_factory=SwapMarketSpec)
    sources: list[MarketSource] = Field(default_factory=_default_swap_sources)
