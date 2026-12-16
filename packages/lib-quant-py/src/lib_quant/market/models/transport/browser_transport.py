import importlib
import time
from typing import Any

from lib_shared.core.utils.field.field import Field

from lib_quant.market.constants import PayloadFormat, TransportStatus
from lib_quant.market.models.semantic_block.semantic_block import RawPayload
from lib_quant.market.models.transport.base_transport import BaseTransport


class BrowserTransport(BaseTransport):
    """
    Optional headless Playwright browser transport for JS-hydrated or anti-bot pages
    (e.g. WSJ client-rendered bond tables or protected quote pages).

    Gracefully reports unavailability if `playwright` is not installed in the runtime.
    """

    name: str = Field(default="browser")

    def supports(self, url: str) -> bool:
        return url.startswith(("http://", "https://"))

    wait_after_load_ms: int = Field(default=1500)
    headless: bool = Field(default=True)

    @staticmethod
    def is_available() -> bool:
        try:
            importlib.import_module("playwright.async_api")
            return True
        except ImportError:
            return False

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

        try:
            async with pw_mod.async_playwright() as p:
                browser = await p.chromium.launch(headless=self.headless)
                try:
                    context = await browser.new_context(
                        user_agent=merged_headers.get("User-Agent"),
                        extra_http_headers={
                            k: v
                            for k, v in merged_headers.items()
                            if k.lower() != "user-agent"
                        },
                    )
                    page = await context.new_page()
                    response = await page.goto(
                        url,
                        wait_until="domcontentloaded",
                        timeout=int(self.timeout_seconds * 1000),
                    )
                    if self.wait_after_load_ms > 0:
                        await page.wait_for_timeout(self.wait_after_load_ms)
                    html = await page.content()
                    http_status = response.status if response else 200
                    latency_ms = (time.perf_counter() - start) * 1000.0
                    return RawPayload(
                        url=url,
                        transport_name=self.name,
                        status=TransportStatus.SUCCESS
                        if http_status < 400
                        else TransportStatus.BLOCKED,
                        http_status=http_status,
                        content_type="text/html",
                        detected_format=self.sniff_format(
                            html, "text/html", format_hint
                        ),
                        text=html,
                        latency_ms=latency_ms,
                    )
                finally:
                    await browser.close()
        except Exception as exc:
            return RawPayload(
                url=url,
                transport_name=self.name,
                status=TransportStatus.NETWORK_ERROR,
                latency_ms=(time.perf_counter() - start) * 1000.0,
                error_message=f"BrowserTransport failed: {type(exc).__name__}: {exc}",
            )
