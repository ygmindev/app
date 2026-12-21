from lib_ai.agent.utils.closeable.closeable import Closeable
from lib_quant.market.constants import PayloadFormat
from lib_quant.market.models.semantic_block.semantic_block import RawPayload
from lib_shared.core.utils.base_model.base_model import BaseModel
from lib_shared.core.utils.field.field import Field

DEFAULT_BROWSER_HEADERS: dict[str, str] = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/138.0.0.0 Safari/537.36"
    ),
    "Accept": (
        "text/html,application/xhtml+xml,application/xml;q=0.9,application/json;q=0.8,*/*;q=0.7"
    ),
    "Accept-Language": "en-US,en;q=0.9",
    "Cache-Control": "no-cache",
}


class BaseTransport(Closeable, BaseModel):
    name: str = Field(default="base")
    timeout_seconds: float = Field(default=15.0)
    default_headers: dict[str, str] = Field(default_factory=lambda: dict(DEFAULT_BROWSER_HEADERS))

    def supports(self, url: str) -> bool:
        """Whether this transport can fetch `url` (checked by `CompositeTransport`)."""
        return True

    def record_key_for_url(self, url: str) -> str | None:
        """Domain key for a single-series URL, if known (lets the collector skip unneeded URLs)."""
        return None

    async def fetch(
        self,
        url: str,
        *,
        headers: dict[str, str] | None = None,
        format_hint: PayloadFormat = PayloadFormat.AUTO,
    ) -> RawPayload:
        raise NotImplementedError

    @staticmethod
    def sniff_format(
        text: str,
        content_type: str | None = None,
        hint: PayloadFormat = PayloadFormat.AUTO,
    ) -> PayloadFormat:
        if hint != PayloadFormat.AUTO:
            return hint
        ct = (content_type or "").lower()
        stripped = text.lstrip()
        if "json" in ct or stripped.startswith(("{", "[")):
            return PayloadFormat.JSON
        if "xml" in ct or stripped.startswith("<?xml") or stripped.startswith("<feed"):
            return PayloadFormat.XML
        if "csv" in ct:
            return PayloadFormat.CSV
        if "html" in ct or "<html" in stripped[:500].lower() or "<table" in stripped.lower():
            return PayloadFormat.HTML
        return PayloadFormat.TEXT
