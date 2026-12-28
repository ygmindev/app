from lib_quant.market.constants import (
    MarketSourceName,
    PayloadFormat,
)
from lib_quant.market.models.endpoint.endpoint import Endpoint
from lib_quant.market.models.extractor.llm_extractor import LlmExtractor
from lib_quant.market.models.market_source.market_source import MarketSource
from lib_quant.market.models.transport.browser_transport import BROWSER_URL_PREFIX
from lib_quant.market.models.transport.derivative_logic_transport import derivative_logic_url
from lib_quant.market.utils.market_service.derivative_logic_source.constants import (
    DerivativeLogicSection,
)

DERIVATIVE_LOGIC_DASHBOARD_URL = "https://derivativelogic.com/interest-rate-dashboard"


def derivative_logic_source(section: DerivativeLogicSection) -> MarketSource:
    return MarketSource(
        name=MarketSourceName.DERIVATIVE_LOGIC,
        endpoints=[Endpoint(url=derivative_logic_url(section), format_hint=PayloadFormat.JSON)],
    )


def derivative_logic_scraped_source() -> MarketSource:
    """LLM only: the rule-based extractor takes the page's "Last Week" column for the rate."""
    return MarketSource(
        name=MarketSourceName.DERIVATIVE_LOGIC_SCRAPED,
        endpoints=[
            Endpoint(
                url=f"{BROWSER_URL_PREFIX}{DERIVATIVE_LOGIC_DASHBOARD_URL}",
                format_hint=PayloadFormat.HTML,
            )
        ],
        extractors=[LlmExtractor()],
    )
