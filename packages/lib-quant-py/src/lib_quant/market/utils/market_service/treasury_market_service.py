from lib_quant.market.constants import (
    MarketSourceName,
    PayloadFormat,
)
from lib_quant.market.models.data_spec.base_data_spec import BaseDataSpec
from lib_quant.market.models.data_spec.treasury_market_spec import TreasuryMarketSpec
from lib_quant.market.models.market_source.market_source import MarketSource
from lib_quant.market.models.transport.fred_transport import (
    FRED_TREASURY_SERIES,
    FRED_URL_PREFIX,
)
from lib_quant.market.models.transport.openbb_transport import OPENBB_URL_PREFIX
from lib_quant.market.utils.data_service.base_data_service import BaseDataService
from lib_quant.market.utils.market_service.derivative_logic_source import (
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
            url=OPENBB_TREASURY_URL,
            format_hint=PayloadFormat.JSON,
        ),
        *[
            MarketSource(
                name=MarketSourceName.FRED,
                url=f"{FRED_URL_PREFIX}{symbol}",
                format_hint=PayloadFormat.JSON,
            )
            for symbol in FRED_TREASURY_SERIES.values()
        ],
        derivative_logic_source(),
    ]


class TreasuryMarketService(BaseDataService):
    """
    US Treasury market service collecting par yields from three ranked sources:
    1. OpenBB (Federal Reserve constant-maturity yields, prior day's close)
    2. FRED (`DGS*` series via `fredapi`; needs `SERVER_FRED_API_KEY`)
    3. Derivative Logic dashboard (scraped; same-day, 2Y-30Y)

    None of them quote prices, coupons or CUSIPs; add a custom `MarketSource` for
    those.
    """

    spec: BaseDataSpec = Field(default_factory=TreasuryMarketSpec)
    sources: list[MarketSource] = Field(default_factory=_default_treasury_sources)
