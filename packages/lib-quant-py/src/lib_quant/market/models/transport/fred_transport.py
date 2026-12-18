import asyncio
import json
from datetime import date, timedelta
from urllib.parse import urlparse

import pandas as pd
from fredapi import Fred
from lib_quant.market.constants import PayloadFormat, TransportStatus
from lib_quant.market.models.semantic_block.semantic_block import RawPayload
from lib_quant.market.models.transport.base_transport import BaseTransport
from lib_shared.core.utils.field.field import Field
from lib_shared.core.utils.get_env import get_env

FRED_URL_PREFIX = "fred://fred.stlouisfed.org/"
FRED_URL_TEMPLATE = FRED_URL_PREFIX + "{symbol}"
FRED_API_KEY_ENV = "SERVER_FRED_API_KEY"
DEFAULT_VALUE_FIELD = "rate"


class FredTransport(BaseTransport):
    """
    Official St. Louis Fed (FRED) observations via `fredapi`.

    One URL per series, `fred://fred.stlouisfed.org/<SERIES_ID>` (e.g. `DGS2`). The
    latest non-missing observation is returned as a JSON object with the same keys
    the market specs already map: `rate` (percent, as published) and `as_of_date`.
    Needs a free key in `SERVER_FRED_API_KEY` (or `api_key`).
    """

    name: str = Field(default="fred")
    api_key: str | None = Field(default=None)
    lookback_days: int = Field(default=30)
    _clients: dict[str, Fred] = Field(is_private=True, default_factory=dict)

    def supports(self, url: str) -> bool:
        return url.startswith(FRED_URL_PREFIX)

    async def fetch(
        self,
        url: str,
        *,
        headers: dict[str, str] | None = None,
        format_hint: PayloadFormat = PayloadFormat.AUTO,
    ) -> RawPayload:
        parsed = urlparse(url)
        series_id = parsed.path.strip("/")
        key = self.api_key or get_env(FRED_API_KEY_ENV)
        if not key:
            return RawPayload(
                url=url,
                transport_name=self.name,
                status=TransportStatus.HTTP_ERROR,
                http_status=401,
                error_message=f"{FRED_API_KEY_ENV} is not set",
            )
        try:
            series = await asyncio.to_thread(self._load_series, series_id, key)
        except Exception as exc:
            return RawPayload(
                url=url,
                transport_name=self.name,
                status=TransportStatus.NETWORK_ERROR,
                error_message=f"{type(exc).__name__}: {exc}"[:300],
            )

        observed = series.dropna()
        if observed.empty:
            return RawPayload(
                url=url,
                transport_name=self.name,
                status=TransportStatus.EMPTY,
                error_message=f"No recent observations for {series_id}",
            )
        as_of = pd.Timestamp(observed.index[-1]).date()
        body = {
            "series_id": series_id,
            DEFAULT_VALUE_FIELD: float(observed.iloc[-1]),
            "as_of_date": as_of.isoformat() if isinstance(as_of, date) else str(as_of),
        }
        return RawPayload(
            url=url,
            transport_name=self.name,
            status=TransportStatus.SUCCESS,
            http_status=200,
            content_type="application/json",
            detected_format=PayloadFormat.JSON,
            text=json.dumps(body),
        )

    def _load_series(self, series_id: str, key: str) -> pd.Series:
        start = (date.today() - timedelta(days=self.lookback_days)).isoformat()
        client = self._clients.get(key)
        if client is None:
            client = Fred(api_key=key)
            self._clients[key] = client
        return client.get_series(series_id, observation_start=start)
