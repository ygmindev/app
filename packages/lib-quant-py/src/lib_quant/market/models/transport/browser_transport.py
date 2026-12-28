import asyncio
import importlib
import time
from typing import Any

from lib_quant.market.constants import PayloadFormat, TransportStatus
from lib_quant.market.models.semantic_block.semantic_block import RawPayload
from lib_quant.market.models.transport.base_transport import BaseTransport
from lib_shared.core.utils.field.field import Field
from lib_shared.core.utils.private_field.private_field import PrivateField

BROWSER_URL_PREFIX = "browser+"


class BrowserTransport(BaseTransport):
    """
    Renders a page, iframes included, in headless Chromium.

    Prefix a URL with `browser+` to always render it: `HttpTransport` does not support
    that scheme, so a page that answers 200 without its data is not accepted as is.
    """

    name: str = Field(default="browser")
    wait_until: str = Field(default="networkidle")
    wait_after_load_ms: int = Field(default=1500)
    wait_for_selector: str | None = Field(default=None)
    include_frames: bool = Field(default=True)
    max_attempts: int = Field(default=2)
    backoff_seconds: float = Field(default=1.0)
    headless: bool = Field(default=True)

    _pw: Any = PrivateField(default=None)
    _browser: Any = PrivateField(default=None)
    _loop: asyncio.AbstractEventLoop | None = PrivateField(default=None)
    _lock: asyncio.Lock | None = PrivateField(default=None)

    def is_supported(self, url: str) -> bool:
        return url.removeprefix(BROWSER_URL_PREFIX).startswith(("http://", "https://"))

    @staticmethod
    def is_available() -> bool:
        try:
            importlib.import_module("playwright.async_api")
            return True
        except ImportError:
            return False

    async def _ensure_browser(self, pw_mod: Any) -> Any:
        loop = asyncio.get_running_loop()
        if self._lock is None or self._loop is not loop:
            self._lock = asyncio.Lock()
        async with self._lock:
            connected = (
                self._browser is not None
                and self._loop is loop
                and bool(self._browser.is_connected())
            )
            if not connected:
                self._pw = await pw_mod.async_playwright().start()
                self._browser = await self._pw.chromium.launch(headless=self.headless)
                self._loop = loop
            return self._browser

    async def _collect_html(self, page: Any) -> str:
        parts = [await page.content()]
        if self.include_frames:
            for frame in page.frames[1:]:
                try:
                    frame_html = await frame.content()
                except Exception:
                    continue
                if frame_html and frame_html.strip():
                    parts.append(frame_html)
        return "\n".join(parts)

    async def _load_once(
        self,
        pw_mod: Any,
        url: str,
        merged_headers: dict[str, str],
        format_hint: PayloadFormat,
        start: float,
    ) -> RawPayload:
        page_url = url.removeprefix(BROWSER_URL_PREFIX)
        timeout_ms = int(self.timeout_seconds * 1000)
        browser = await self._ensure_browser(pw_mod)
        context = await browser.new_context(
            user_agent=merged_headers.get("User-Agent"),
            extra_http_headers={
                k: v for k, v in merged_headers.items() if k.lower() != "user-agent"
            },
        )
        try:
            page = await context.new_page()
            try:
                response = await page.goto(
                    page_url,
                    wait_until=self.wait_until,
                    timeout=timeout_ms,
                )
            except Exception:
                if self.wait_until == "domcontentloaded":
                    raise
                response = await page.goto(
                    page_url,
                    wait_until="domcontentloaded",
                    timeout=timeout_ms,
                )
            if self.wait_for_selector:
                await page.wait_for_selector(self.wait_for_selector, timeout=timeout_ms)
            if self.wait_after_load_ms > 0:
                await page.wait_for_timeout(self.wait_after_load_ms)
            html = await self._collect_html(page)
            http_status = response.status if response else 200
            latency_ms = (time.perf_counter() - start) * 1000.0
            return RawPayload(
                url=url,
                transport_name=self.name,
                status=TransportStatus.SUCCESS if http_status < 400 else TransportStatus.BLOCKED,
                http_status=http_status,
                content_type="text/html",
                detected_format=self.infer_format(html, "text/html", format_hint),
                text=html,
                latency_ms=latency_ms,
            )
        finally:
            await context.close()

    async def fetch(
        self,
        url: str,
        *,
        headers: dict[str, str] | None = None,
        format_hint: PayloadFormat = PayloadFormat.AUTO,
    ) -> RawPayload:
        start = time.perf_counter()
        if not self.is_available():
            return RawPayload(
                url=url,
                transport_name=self.name,
                status=TransportStatus.NETWORK_ERROR,
                latency_ms=(time.perf_counter() - start) * 1000.0,
                error_message="Playwright is not installed; browser transport skipped",
            )

        pw_mod: Any = importlib.import_module("playwright.async_api")
        merged_headers = {**self.default_headers, **(headers or {})}
        last_exc: Exception | None = None

        for attempt in range(1, max(1, self.max_attempts) + 1):
            try:
                return await self._load_once(pw_mod, url, merged_headers, format_hint, start)
            except Exception as exc:
                last_exc = exc
                if attempt < self.max_attempts and self.backoff_seconds > 0:
                    await asyncio.sleep(self.backoff_seconds * attempt)

        return RawPayload(
            url=url,
            transport_name=self.name,
            status=TransportStatus.NETWORK_ERROR,
            latency_ms=(time.perf_counter() - start) * 1000.0,
            error_message=f"BrowserTransport failed: {type(last_exc).__name__}: {last_exc}",
        )

    async def aclose(self) -> None:
        if self._loop is asyncio.get_running_loop():
            if self._browser is not None:
                try:
                    await self._browser.close()
                except Exception:
                    pass
            if self._pw is not None:
                try:
                    await self._pw.stop()
                except Exception:
                    pass
        self._browser = None
        self._pw = None
        self._loop = None
        self._lock = None
