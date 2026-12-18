from enum import StrEnum

from lib_quant.datetime.models.period.period import Period


class MarketDomain(StrEnum):
    TREASURY = "TREASURY"
    SOFR = "SOFR"
    SWAP = "SWAP"


class MarketSourceName(StrEnum):
    OPENBB = "openbb"
    FRED = "fred"
    DERIVATIVE_LOGIC = "derivative_logic"


class PayloadFormat(StrEnum):
    AUTO = "AUTO"
    HTML = "HTML"
    JSON = "JSON"
    XML = "XML"
    CSV = "CSV"
    TEXT = "TEXT"


class SemanticBlockType(StrEnum):
    STRUCTURED_FEED = "STRUCTURED_FEED"
    TABLE = "TABLE"
    SCRIPT_JSON = "SCRIPT_JSON"
    KEY_VALUE = "KEY_VALUE"
    TEXT_SNIPPET = "TEXT_SNIPPET"


class ExtractionTier(StrEnum):
    CACHED_RULE = "CACHED_RULE"
    DETERMINISTIC_FEED = "DETERMINISTIC_FEED"
    DETERMINISTIC_TABLE = "DETERMINISTIC_TABLE"
    DETERMINISTIC_SCRIPT_JSON = "DETERMINISTIC_SCRIPT_JSON"
    DETERMINISTIC_KV = "DETERMINISTIC_KV"
    LLM_EXTRACTED = "LLM_EXTRACTED"


class TransportStatus(StrEnum):
    SUCCESS = "SUCCESS"
    BLOCKED = "BLOCKED"
    UNHYDRATED_SHELL = "UNHYDRATED_SHELL"
    HTTP_ERROR = "HTTP_ERROR"
    NETWORK_ERROR = "NETWORK_ERROR"
    EMPTY = "EMPTY"


class ValidationSeverity(StrEnum):
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"


class TreasurySecurityType(StrEnum):
    BILL = "BILL"
    NOTE = "NOTE"
    BOND = "BOND"
    TIPS = "TIPS"
    FRN = "FRN"


class SofrRateType(StrEnum):
    OVERNIGHT = "OVERNIGHT"
    AVG_30D = "AVG_30D"
    AVG_90D = "AVG_90D"
    AVG_180D = "AVG_180D"
    TERM_1M = "TERM_1M"
    TERM_3M = "TERM_3M"
    TERM_6M = "TERM_6M"
    TERM_12M = "TERM_12M"


DEFAULT_TREASURY_TENORS: tuple[Period, ...] = (
    Period(months=3),
    Period(months=6),
    Period(years=1),
    Period(years=2),
    Period(years=5),
    Period(years=10),
    Period(years=30),
)

DEFAULT_SOFR_KEYS: tuple[str, ...] = (
    SofrRateType.OVERNIGHT,
    SofrRateType.AVG_30D,
    SofrRateType.AVG_90D,
    SofrRateType.AVG_180D,
)

DEFAULT_SWAP_TENORS: tuple[Period, ...] = (
    Period(years=1),
    Period(years=2),
    Period(years=3),
    Period(years=5),
    Period(years=7),
    Period(years=10),
    Period(years=15),
    Period(years=30),
)

DERIVATIVE_LOGIC_RATES_URL = (
    "https://www.thefinancials.com/Widget.aspx"
    "?pid=DEVLOGIC&wid=0366307954&width=100%&chartlocation=r&mode=js"
)
DERIVATIVE_LOGIC_HEADERS: dict[str, str] = {
    "Referer": "https://derivativelogic.com/interest-rate-dashboard",
}
