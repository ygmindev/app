from lib_shared.core.utils.field.field import Field

from lib_quant.market.constants import (
    DEFAULT_SOFR_KEYS,
    DERIVATIVE_LOGIC_HEADERS,
    DERIVATIVE_LOGIC_RATES_URL,
    MarketSourceName,
    PayloadFormat,
    SofrRateType,
)
from lib_quant.market.models.collector.base_market_collector import BaseMarketCollector
from lib_quant.market.models.market_record.sofr_rate_record import SofrRateRecord
from lib_quant.market.models.market_source.market_source import MarketSource
from lib_quant.market.models.market_spec.sofr_market_spec import SofrMarketSpec
from lib_quant.market.models.transport.fred_transport import FRED_URL_PREFIX
from lib_quant.market.models.transport.openbb_transport import OPENBB_URL_PREFIX

FRED_URL_TEMPLATE = FRED_URL_PREFIX + "{symbol}"
OPENBB_SOFR_URL = (
    OPENBB_URL_PREFIX + "fixedincome.rate.sofr?provider=federal_reserve&latest=1"
)

FRED_SOFR_SERIES: dict[str, str] = {
    SofrRateType.OVERNIGHT: "SOFR",
    SofrRateType.AVG_30D: "SOFR30DAYAVG",
    SofrRateType.AVG_90D: "SOFR90DAYAVG",
    SofrRateType.AVG_180D: "SOFR180DAYAVG",
}

class SofrMarketCollector(BaseMarketCollector[SofrRateRecord]):
    """
    SOFR fixings from three ranked sources, each collected in full:
    1. OpenBB (Federal Reserve): overnight rate
    2. FRED: overnight rate and the 30/90/180-day compounded averages
    3. Derivative Logic dashboard (scraped): overnight, 30-day average and Term SOFR
    """

    rate_types: list[str] = Field(default_factory=lambda: list(DEFAULT_SOFR_KEYS))

    def build_spec(self) -> SofrMarketSpec:
        return SofrMarketSpec(target_keys=list(self.rate_types))

    def default_sources(self) -> list[MarketSource]:
        return [
            MarketSource(
                name=MarketSourceName.OPENBB,
                url=OPENBB_SOFR_URL,
                format_hint=PayloadFormat.JSON,
                static_hints={"record_key": SofrRateType.OVERNIGHT},
            ),
            MarketSource(
                name=MarketSourceName.FRED,
                url_template=FRED_URL_TEMPLATE,
                symbol_by_key={
                    key: series
                    for key, series in FRED_SOFR_SERIES.items()
                    if key in self.rate_types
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
