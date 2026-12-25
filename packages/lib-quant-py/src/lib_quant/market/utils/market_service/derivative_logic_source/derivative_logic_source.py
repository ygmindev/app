from lib_quant.market.constants import (
    DERIVATIVE_LOGIC_DASHBOARD_URL,
    MarketSourceName,
    PayloadFormat,
)
from lib_quant.market.models.data_source.data_source import DataSource


def derivative_logic_source() -> DataSource:
    return DataSource(
        name=MarketSourceName.DERIVATIVE_LOGIC,
        url=DERIVATIVE_LOGIC_DASHBOARD_URL,
        format_hint=PayloadFormat.HTML,
    )
