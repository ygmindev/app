from lib_shared.core.utils.field.field import Field

from lib_quant.datetime.models.period.period import Period
from lib_quant.market.constants import (
    DEFAULT_SWAP_TENORS,
    DERIVATIVE_LOGIC_HEADERS,
    DERIVATIVE_LOGIC_RATES_URL,
    MarketSourceName,
    PayloadFormat,
)
from lib_quant.market.models.collector.base_market_collector import BaseMarketCollector
from lib_quant.market.models.market_record.swap_rate_record import SwapRateRecord
from lib_quant.market.models.market_source.market_source import MarketSource
from lib_quant.market.models.market_spec.swap_market_spec import SwapMarketSpec
from lib_quant.market.models.transport.openbb_transport import OPENBB_URL_PREFIX
from lib_quant.market.utils.financial_parser.financial_parser import FinancialParser

OPENBB_OIS_URL = OPENBB_URL_PREFIX + "cftc.ois_curve?provider=cftc"


class SwapMarketCollector(BaseMarketCollector[SwapRateRecord]):
    """
    USD SOFR OIS par swap rates, collected in full from the sources that carry them:
    1. OpenBB CFTC OIS curve (DTCC-derived, 1W-30Y)
    2. (FRED publishes no swap rates, so there is no second level here)
    3. Derivative Logic dashboard (scraped; same-day, 2Y-10Y)
    """

    tenors: list[Period | str] = Field(
        default_factory=lambda: list(DEFAULT_SWAP_TENORS)
    )

    @property
    def tenor_labels(self) -> list[str]:
        return [FinancialParser.as_tenor_label(t) for t in self.tenors]

    def build_spec(self) -> SwapMarketSpec:
        return SwapMarketSpec(target_keys=self.tenor_labels)

    def default_sources(self) -> list[MarketSource]:
        return [
            MarketSource(
                name=MarketSourceName.OPENBB,
                url=OPENBB_OIS_URL,
                format_hint=PayloadFormat.JSON,
            ),
            MarketSource(
                name=MarketSourceName.DERIVATIVE_LOGIC,
                url=DERIVATIVE_LOGIC_RATES_URL,
                headers=dict(DERIVATIVE_LOGIC_HEADERS),
                format_hint=PayloadFormat.HTML,
            ),
        ]
