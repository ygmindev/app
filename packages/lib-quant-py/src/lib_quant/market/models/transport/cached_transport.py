import asyncio
import time
from functools import cache

from lib_quant.market.constants import PayloadFormat, TransportStatus
from lib_quant.market.models.semantic_block.semantic_block import RawPayload
from lib_quant.market.models.transport.base_transport import BaseTransport
from lib_quant.market.models.transport.composite_transport import CompositeTransport
from lib_shared.core.utils.field.field import Field


class CachedTransport(BaseTransport):
    """
    Shared URL cache around any `BaseTransport`.

    Coalesces concurrent in-flight fetches for the same URL via an `asyncio.Future`
    and reuses successful `RawPayload`s for `ttl_seconds` across services and
    fallback extractor retries.
    """

    name: str = Field(default="cached")
    inner: BaseTransport = Field(default_factory=CompositeTransport)
    ttl_seconds: float | None = Field(default=60.0)
    _cache: dict[str, tuple[float, RawPayload]] = Field(is_private=True, default_factory=dict)
    _inflight: dict[str, asyncio.Future[RawPayload]] = Field(is_private=True, default_factory=dict)

    @property
    def node(self) -> BaseTransport:
        return self.inner

    def is_supported(self, url: str) -> bool:
        return self.inner.is_supported(url)

    def record_key_for_url(self, url: str) -> str | None:
        return self.inner.record_key_for_url(url)

    def clear(self) -> None:
        self._cache.clear()
        self._inflight.clear()

    async def fetch(
        self,
        url: str,
        *,
        headers: dict[str, str] | None = None,
        format_hint: PayloadFormat = PayloadFormat.AUTO,
    ) -> RawPayload:
        if (entry := self._cache.get(url)) is not None:
            cached_at, payload = entry
            if self.ttl_seconds is None or (time.monotonic() - cached_at) < self.ttl_seconds:
                return payload
            self._cache.pop(url, None)

        if (existing := self._inflight.get(url)) is not None:
            return await asyncio.shield(existing)

        loop = asyncio.get_running_loop()
        future: asyncio.Future[RawPayload] = loop.create_future()
        self._inflight[url] = future
        try:
            payload = await self.inner.fetch(url, headers=headers, format_hint=format_hint)
            if payload.status == TransportStatus.SUCCESS:
                self._cache[url] = (time.monotonic(), payload)
            if not future.done():
                future.set_result(payload)
            return payload
        except BaseException as exc:
            if not future.done():
                future.set_exception(exc)
                future.exception()
            raise
        finally:
            self._inflight.pop(url, None)


@cache
def default_market_transport() -> CachedTransport:
    return CachedTransport()
