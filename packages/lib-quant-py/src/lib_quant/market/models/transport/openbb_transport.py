import asyncio
import inspect
import json
from datetime import date, timedelta
from typing import Any
from urllib.parse import parse_qsl, urlparse

import pandas as pd
from lib_quant.market.constants import PayloadFormat, TransportStatus
from lib_quant.market.models.semantic_block.semantic_block import RawPayload
from lib_quant.market.models.transport.base_transport import BaseTransport
from lib_shared.core.utils.field.field import Field

OPENBB_URL_PREFIX = "openbb://"
LATEST_PARAM = "latest"


class OpenBBTransport(BaseTransport):
    """
    Open Data Platform by OpenBB commands as a data source.

    A URL names one command and its arguments:
    `openbb://fixedincome.rate.sofr?provider=federal_reserve&latest=1`. The result
    DataFrame (index included, e.g. `date`) is returned as a JSON list of rows, which
    the market specs already know how to map.

    - Commands that take `start_date` get `today - lookback_days` unless the URL sets
      one, so a call doesn't download a series' full history.
    - `latest=N` keeps only the rows of the last N distinct dates.
    """

    name: str = Field(default="openbb")
    timeout_seconds: float = Field(default=90.0)
    lookback_days: int = Field(default=14)

    def is_supported(self, url: str) -> bool:
        return url.startswith(OPENBB_URL_PREFIX)

    async def fetch(
        self,
        url: str,
        *,
        headers: dict[str, str] | None = None,
        format_hint: PayloadFormat = PayloadFormat.AUTO,
    ) -> RawPayload:
        parsed = urlparse(url)
        command, params = parsed.netloc, dict(parse_qsl(parsed.query))
        try:
            self._load_obb()
            frame = await asyncio.wait_for(
                asyncio.to_thread(self._run_command, command, params),
                timeout=self.timeout_seconds,
            )
        except Exception as exc:
            return RawPayload(
                url=url,
                transport_name=self.name,
                status=TransportStatus.NETWORK_ERROR,
                error_message=f"{type(exc).__name__}: {exc}".strip()[:300],
            )

        if frame.empty:
            return RawPayload(
                url=url,
                transport_name=self.name,
                status=TransportStatus.EMPTY,
                error_message=f"openbb {command} returned no rows",
            )
        rows = frame.astype(object).where(frame.notna(), None).to_dict("records")
        if command == "fixedincome.rate.sofr":
            for row in rows:
                row.setdefault("rate_type", "OVERNIGHT")
                row.setdefault("record_key", "OVERNIGHT")
        return RawPayload(
            url=url,
            transport_name=self.name,
            status=TransportStatus.SUCCESS,
            http_status=200,
            content_type="application/json",
            detected_format=PayloadFormat.JSON,
            text=json.dumps(rows, default=str),
        )

    @staticmethod
    def _load_obb() -> Any:
        from openbb import obb

        return obb

    def _run_command(self, command: str, params: dict[str, str]) -> pd.DataFrame:
        func = self._load_obb()
        for part in command.split("."):
            if not part or part.startswith("_"):
                raise ValueError(f"Invalid OpenBB command: {command!r}")
            func = getattr(func, part)
        if not callable(func):
            raise ValueError(f"{command!r} is not an OpenBB command")

        kwargs = dict(params)
        latest = int(kwargs.pop(LATEST_PARAM, 0))
        if "start_date" in inspect.signature(func).parameters:
            kwargs.setdefault(
                "start_date",
                (date.today() - timedelta(days=self.lookback_days)).isoformat(),
            )

        frame = func(**kwargs).to_df()
        frame = frame.reset_index(drop=frame.index.name is None)
        if latest > 0 and "date" in frame.columns:
            keep = sorted(frame["date"].dropna().unique())[-latest:]
            frame = frame[frame["date"].isin(keep)]
        return frame
