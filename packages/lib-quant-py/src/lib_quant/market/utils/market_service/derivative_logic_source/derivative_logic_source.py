from lib_quant.market.constants import (
    MarketSourceName,
    PayloadFormat,
)
from lib_quant.market.models.data_source.data_source import DataSource
from lib_quant.market.models.extractor.base_extractor import BaseExtractor
from lib_quant.market.models.extractor.llm_extractor import LlmExtractor
from lib_quant.market.models.transport.browser_transport import BROWSER_URL_PREFIX
from lib_quant.market.models.transport.derivative_logic_transport import derivative_logic_url
from lib_quant.market.utils.market_service.derivative_logic_source.constants import (
    DerivativeLogicSection,
)

DERIVATIVE_LOGIC_DASHBOARD_URL = "https://derivativelogic.com/interest-rate-dashboard"


def derivative_logic_source(section: DerivativeLogicSection) -> DataSource:
    return DataSource(
        name=MarketSourceName.DERIVATIVE_LOGIC,
        url=derivative_logic_url(section),
        format_hint=PayloadFormat.JSON,
    )


def derivative_logic_scraped_source() -> DataSource:
    return DataSource(
        name=MarketSourceName.DERIVATIVE_LOGIC_SCRAPED,
        url=f"{BROWSER_URL_PREFIX}{DERIVATIVE_LOGIC_DASHBOARD_URL}",
        format_hint=PayloadFormat.HTML,
    )


def derivative_logic_extractors() -> dict[str, BaseExtractor]:
    return {MarketSourceName.DERIVATIVE_LOGIC_SCRAPED: LlmExtractor()}
