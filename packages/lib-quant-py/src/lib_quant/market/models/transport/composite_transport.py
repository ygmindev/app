from lib_quant.market.constants import PayloadFormat, TransportStatus
from lib_quant.market.models.semantic_block.semantic_block import RawPayload
from lib_quant.market.models.transport.base_transport import BaseTransport
from lib_quant.market.models.transport.browser_transport import (
    BROWSER_URL_PREFIX,
    BrowserTransport,
)
from lib_quant.market.models.transport.derivative_logic_transport import (
    DerivativeLogicTransport,
)
from lib_quant.market.models.transport.fred_transport import FredTransport
from lib_quant.market.models.transport.http_transport import HttpTransport
from lib_quant.market.models.transport.openbb_transport import OpenBBTransport
from lib_shared.core.utils.field.field import Field


class CompositeTransport(BaseTransport):
    """
    Multi-tier transport waterfall: tries fast `HttpTransport` first, and automatically
    escalates to `BrowserTransport` (when available) if blocked or unhydrated.
    Transports whose `is_supported` is False for a URL (e.g. `FredTransport` for `fred://`,
    `OpenBBTransport` for `openbb://`) are skipped, so one collector can mix web
    pages and API series.
    """

    name: str = Field(default="composite")
    transports: list[BaseTransport] = Field(
        default_factory=lambda: [
            HttpTransport(),
            BrowserTransport(),
            DerivativeLogicTransport(),
            FredTransport(),
            OpenBBTransport(),
        ]
    )

    def record_key_for_url(self, url: str) -> str | None:
        for transport in self.transports:
            if transport.is_supported(url):
                key = transport.record_key_for_url(url)
                if key is not None:
                    return key
        return None

    @property
    def nodes(self) -> list[BaseTransport]:
        return self.transports

    async def fetch(
        self,
        url: str,
        *,
        headers: dict[str, str] | None = None,
        format_hint: PayloadFormat = PayloadFormat.AUTO,
    ) -> RawPayload:
        first_failure: RawPayload | None = None
        for transport in self.transports:
            if not transport.is_supported(url):
                continue
            if (
                isinstance(transport, BrowserTransport)
                and not transport.is_available()
                and not url.startswith(BROWSER_URL_PREFIX)
            ):
                continue
            payload = await transport.fetch(
                url,
                headers=headers,
                format_hint=format_hint,
            )
            if payload.status == TransportStatus.SUCCESS:
                return payload
            if first_failure is None:
                first_failure = payload

        return first_failure or RawPayload(
            url=url,
            transport_name=self.name,
            status=TransportStatus.NETWORK_ERROR,
            error_message="No transports configured",
        )
