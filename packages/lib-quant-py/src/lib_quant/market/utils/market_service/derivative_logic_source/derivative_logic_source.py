from lib_quant.market.constants import (
    DERIVATIVE_LOGIC_DASHBOARD_URL,
    MarketSourceName,
    PayloadFormat,
)
from lib_quant.market.models.market_source.market_source import MarketSource


def derivative_logic_source() -> MarketSource:
    return MarketSource(
        name=MarketSourceName.DERIVATIVE_LOGIC,
        url=DERIVATIVE_LOGIC_DASHBOARD_URL,
        format_hint=PayloadFormat.HTML,
    )
