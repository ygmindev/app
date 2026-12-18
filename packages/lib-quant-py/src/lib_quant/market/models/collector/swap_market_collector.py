from lib_quant.datetime.models.period.period import Period
from lib_quant.market.constants import (
    DEFAULT_SWAP_TENORS,
    MarketSourceName,
    PayloadFormat,
)
from lib_quant.market.models.collector.base_market_collector import (
    BaseMarketCollector,
    derivative_logic_source,
)
from lib_quant.market.models.market_record.swap_rate_record import SwapRateRecord
from lib_quant.market.models.market_source.market_source import MarketSource
from lib_quant.market.models.market_spec.swap_market_spec import SwapMarketSpec
from lib_quant.market.models.transport.openbb_transport import OPENBB_URL_PREFIX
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


class SwapMarketCollector(BaseMarketCollector[SwapRateRecord]):
    """
    USD SOFR OIS par swap rates, collected in full from the sources that carry them:
    1. OpenBB CFTC OIS curve (DTCC-derived, 1W-30Y)
    2. (FRED publishes no swap rates, so there is no second level here)
    3. Derivative Logic dashboard (scraped; same-day, 2Y-10Y)
    """

    sources: list[MarketSource] = Field(default_factory=_default_swap_sources)
    tenors: list[Period | str] = Field(default_factory=lambda: list(DEFAULT_SWAP_TENORS))

    def build_spec(self) -> SwapMarketSpec:
        return SwapMarketSpec(target_keys=self.tenors)
