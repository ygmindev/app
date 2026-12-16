from lib_shared.core.utils.field.field import Field

from lib_quant.datetime.models.period.period import Period
from lib_quant.market.constants import (
    DEFAULT_TREASURY_TENORS,
    DERIVATIVE_LOGIC_HEADERS,
    DERIVATIVE_LOGIC_RATES_URL,
    MarketSourceName,
    PayloadFormat,
)
from lib_quant.market.models.collector.base_market_collector import BaseMarketCollector
from lib_quant.market.models.market_record.treasury_rate_record import (
    TreasuryRateRecord,
)
from lib_quant.market.models.market_source.market_source import MarketSource
from lib_quant.market.models.market_spec.treasury_market_spec import TreasuryMarketSpec
from lib_quant.market.models.transport.fred_transport import FRED_URL_PREFIX
from lib_quant.market.models.transport.openbb_transport import OPENBB_URL_PREFIX
from lib_quant.market.utils.financial_parser.financial_parser import FinancialParser

FRED_URL_TEMPLATE = FRED_URL_PREFIX + "{symbol}"
OPENBB_TREASURY_URL = (
    OPENBB_URL_PREFIX
    + "fixedincome.government.treasury_rates?provider=federal_reserve&latest=1"
)

FRED_TREASURY_SERIES: dict[str, str] = {
    "1M": "DGS1MO",
    "3M": "DGS3MO",
    "6M": "DGS6MO",
    "1Y": "DGS1",
    "2Y": "DGS2",
    "3Y": "DGS3",
    "5Y": "DGS5",
    "7Y": "DGS7",
    "10Y": "DGS10",
    "20Y": "DGS20",
    "30Y": "DGS30",
}


class TreasuryMarketCollector(BaseMarketCollector[TreasuryRateRecord]):
    """
    US Treasury par yields from three ranked sources, each collected in full:
    1. OpenBB (Federal Reserve constant-maturity yields, prior day's close)
    2. FRED (`DGS*` series via `fredapi`; needs `SERVER_FRED_API_KEY`)
    3. Derivative Logic dashboard (scraped; same-day, 2Y-30Y)

    None of them quote prices, coupons or CUSIPs; add a custom `MarketSource` for
    those.
    """

    tenors: list[Period | str] = Field(
        default_factory=lambda: list(DEFAULT_TREASURY_TENORS)
    )
    derive_missing_price: bool = Field(default=False)

    @property
    def tenor_labels(self) -> list[str]:
        return [FinancialParser.as_tenor_label(t) for t in self.tenors]

    def build_spec(self) -> TreasuryMarketSpec:
        return TreasuryMarketSpec(
            target_keys=self.tenor_labels,
            derive_missing_price=self.derive_missing_price,
        )

    def default_sources(self) -> list[MarketSource]:
        return [
            MarketSource(
                name=MarketSourceName.OPENBB,
                url=OPENBB_TREASURY_URL,
                format_hint=PayloadFormat.JSON,
            ),
            MarketSource(
                name=MarketSourceName.FRED,
                url_template=FRED_URL_TEMPLATE,
                symbol_by_key={
                    label: FRED_TREASURY_SERIES[label]
                    for label in self.tenor_labels
                    if label in FRED_TREASURY_SERIES
                },
                format_hint=PayloadFormat.JSON,
            ),
            MarketSource(
                name=MarketSourceName.DERIVATIVE_LOGIC,
                url=DERIVATIVE_LOGIC_RATES_URL,
                headers=dict(DERIVATIVE_LOGIC_HEADERS),
                format_hint=PayloadFormat.HTML,
            ),
        ]
