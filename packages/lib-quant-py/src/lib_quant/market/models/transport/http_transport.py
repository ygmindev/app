import asyncio
import re
import time

import httpx
from lib_quant.market.constants import PayloadFormat, TransportStatus
from lib_quant.market.models.semantic_block.semantic_block import RawPayload
from lib_quant.market.models.transport.base_transport import BaseTransport
from lib_shared.core.utils.field.field import Field
from lib_shared.core.utils.private_field.private_field import PrivateField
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
_HYDRATED_HTML_MARKERS: tuple[str, ...] = (
    "<table",
    "__next_data__",
    "__initial_state__",
    "application/ld+json",
    "widgettablecell",
    "innerhtml",
)
_EMPTY_SPA_ROOT_RE = re.compile(
    r'<div[^>]+id=["\'](?:root|app|__next)["\'][^>]*>\s*</div>',
    re.IGNORECASE,
)


def _is_unhydrated_html(body: str) -> bool:
    lower = body.lower()
    if any(marker in lower for marker in _HYDRATED_HTML_MARKERS):
        return False
    return (
        lower.count("loading") >= 2
        or "<iframe" in lower
        or "widget.aspx" in lower
        or _EMPTY_SPA_ROOT_RE.search(body) is not None
    )


class HttpTransport(BaseTransport):
    """Pooled `httpx.AsyncClient` transport with anti-bot and unhydrated-shell classification."""

    name: str = Field(default="http")
    max_retries: int = Field(default=2)
    backoff_seconds: float = Field(default=0.5)
    http_transport: httpx.AsyncBaseTransport | None = Field(default=None)

    _client: httpx.AsyncClient | None = PrivateField(default=None)
    _loop: asyncio.AbstractEventLoop | None = PrivateField(default=None)

    def is_supported(self, url: str) -> bool:
        return url.startswith(("http://", "https://"))

    def _ensure_client(self) -> httpx.AsyncClient:
        loop = asyncio.get_running_loop()
        if self._client is None or self._client.is_closed or self._loop is not loop:
            self._client = httpx.AsyncClient(
                headers=self.default_headers,
                timeout=self.timeout_seconds,
                follow_redirects=True,
                transport=self.http_transport,
            )
            self._loop = loop
        return self._client

    async def _send_get(self, url: str, headers: dict[str, str] | None) -> httpx.Response:
        client = self._ensure_client()
        merged = {**self.default_headers, **(headers or {})}
        for attempt in range(self.max_retries + 1):
            is_last = attempt >= self.max_retries
            try:
                resp = await client.get(url, headers=merged)
            except httpx.TransportError:
                if is_last:
                    raise
            else:
                if resp.status_code < 500 or is_last:
                    return resp
            if self.backoff_seconds > 0:
                await asyncio.sleep(self.backoff_seconds * (2**attempt))
        raise RuntimeError("unreachable")

    async def fetch(
        self,
        url: str,
        *,
        headers: dict[str, str] | None = None,
        format_hint: PayloadFormat = PayloadFormat.AUTO,
    ) -> RawPayload:
        start = time.perf_counter()
        try:
            resp = await self._send_get(url, headers)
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
        detected_format = self.infer_format(body, payload.content_type, format_hint)
        if detected_format == PayloadFormat.HTML and _is_unhydrated_html(body):
            return payload.clone(
                status=TransportStatus.UNHYDRATED_SHELL,
                detected_format=detected_format,
                text=body,
                error_message="Client-rendered HTML shell without hydrated data",
            )
        return payload.clone(
            status=TransportStatus.SUCCESS,
            detected_format=detected_format,
            text=body,
        )

    async def aclose(self) -> None:
        if self._client is not None and not self._client.is_closed:
            try:
                if self._loop is asyncio.get_running_loop():
                    await self._client.aclose()
            except Exception:
                pass
        self._client = None
        self._loop = None
