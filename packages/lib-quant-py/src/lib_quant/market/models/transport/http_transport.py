import time

import httpx
from lib_quant.market.constants import PayloadFormat, TransportStatus
from lib_quant.market.models.semantic_block.semantic_block import RawPayload
from lib_quant.market.models.transport.base_transport import BaseTransport
from lib_shared.core.utils.field.field import Field
from lib_shared.http.utils.constants import HttpMethod
from lib_shared.http.utils.http_client.http_client import HttpClient
from lib_shared.http.utils.http_response.constants import HttpStatusCode

_BLOCKED_STATUSES: frozenset[int] = frozenset(
    {
        HttpStatusCode.UNAUTHORIZED.value,
        HttpStatusCode.FORBIDDEN.value,
        HttpStatusCode.TOO_MANY_REQUESTS.value,
    }
)
_ANTI_BOT_MARKERS: tuple[str, ...] = (
    "captcha-delivery.com",
    "datadome",
    "cf-chl-bypass",
    "just a moment...",
    "access denied",
    "please enable js and disable any ad blocker",
    "perimeterx",
)


class HttpTransport(BaseTransport):
    """`HttpClient`-backed transport with anti-bot/status classification."""

    name: str = Field(default="http")

    def supports(self, url: str) -> bool:
        return url.startswith(("http://", "https://"))

    max_retries: int = Field(default=2)
    backoff_seconds: float = Field(default=0.5)
    http_transport: httpx.AsyncBaseTransport | None = Field(default=None)
    _client: HttpClient | None = Field(is_private=True, default=None)

    @property
    def client(self) -> HttpClient:
        if self._client is None:
            self._client = HttpClient(
                headers=self.default_headers,
                timeout=self.timeout_seconds,
                follow_redirects=True,
                max_retries=self.max_retries,
                backoff_seconds=self.backoff_seconds,
                transport=self.http_transport,
            )
        return self._client

    async def fetch(
        self,
        url: str,
        *,
        headers: dict[str, str] | None = None,
        format_hint: PayloadFormat = PayloadFormat.AUTO,
    ) -> RawPayload:
        start = time.perf_counter()
        try:
            resp = await self.client.send(HttpMethod.GET, url, headers=headers)
        except httpx.TransportError as exc:
            return RawPayload(
                url=url,
                transport_name=self.name,
                status=TransportStatus.NETWORK_ERROR,
                latency_ms=(time.perf_counter() - start) * 1000.0,
                error_message=f"{type(exc).__name__}: {exc}",
            )

        body = resp.text or ""
        payload = RawPayload(
            url=url,
            transport_name=self.name,
            http_status=resp.status_code,
            content_type=resp.headers.get("content-type"),
            latency_ms=(time.perf_counter() - start) * 1000.0,
        )

        if resp.status_code in _BLOCKED_STATUSES:
            return payload.clone(
                status=TransportStatus.BLOCKED,
                text=body[:2000],
                error_message=f"HTTP {resp.status_code} access blocked",
            )
        if resp.status_code >= 400:
            return payload.clone(
                status=TransportStatus.HTTP_ERROR,
                text=body[:2000],
                error_message=f"HTTP {resp.status_code}",
            )
        if not body.strip():
            return payload.clone(
                status=TransportStatus.EMPTY,
                error_message="Empty HTTP response body",
            )
        lower_head = body[:8000].lower()
        if len(body) < 15_000 and any(m in lower_head for m in _ANTI_BOT_MARKERS):
            return payload.clone(
                status=TransportStatus.BLOCKED,
                text=body[:2000],
                error_message="Anti-bot challenge detected in HTML body",
            )
        return payload.clone(
            status=TransportStatus.SUCCESS,
            detected_format=self.sniff_format(body, payload.content_type, format_hint),
            text=body,
        )
