import json
from typing import Any
from urllib.parse import parse_qs, quote, urlparse

from lib_quant.market.constants import PayloadFormat, TransportStatus
from lib_quant.market.models.semantic_block.semantic_block import RawPayload
from lib_quant.market.models.transport.http_transport import HttpTransport
from lib_shared.core.utils.field.field import Field

DERIVATIVE_LOGIC_URL_PREFIX = "derivativelogic://current/rates?section="
# the feed behind the iframe on https://derivativelogic.com/interest-rate-dashboard
DERIVATIVE_LOGIC_FEED_URL = "https://5g4qnrqn4m.us-west-2.awsapprunner.com/current/rates"


def derivative_logic_url(section: str) -> str:
    return f"{DERIVATIVE_LOGIC_URL_PREFIX}{quote(section)}"


class DerivativeLogicTransport(HttpTransport):
    name: str = Field(default="derivative_logic")

    def is_supported(self, url: str) -> bool:
        return url.startswith(DERIVATIVE_LOGIC_URL_PREFIX)

    async def fetch(
        self,
        url: str,
        *,
        headers: dict[str, str] | None = None,
        format_hint: PayloadFormat = PayloadFormat.AUTO,
    ) -> RawPayload:
        section = parse_qs(urlparse(url).query)["section"][0]
        payload = await super().fetch(
            DERIVATIVE_LOGIC_FEED_URL,
            headers=headers,
            format_hint=PayloadFormat.JSON,
        )
        payload = payload.clone(url=url)
        if payload.status != TransportStatus.SUCCESS:
            return payload

        try:
            rows = self._section_rows(json.loads(payload.text), section)
        except (AttributeError, KeyError, TypeError, ValueError) as exc:
            return payload.clone(
                status=TransportStatus.EMPTY,
                text="",
                error_message=f"Unexpected feed format: {type(exc).__name__}: {exc}"[:300],
            )
        if not rows:
            return payload.clone(
                status=TransportStatus.EMPTY,
                text="",
                error_message=f"No '{section}' section in the feed",
            )
        return payload.clone(text=json.dumps(rows))

    @staticmethod
    def _section_rows(feed: list[dict[str, Any]], section: str) -> list[dict[str, str]]:
        return [
            {
                "name": row["name"],
                "rate": f"{row['current_value']}%",
                "as_of_date": row["current_date"],
            }
            for row in feed
            if row["type"] == section and row["current_value"] is not None
        ]
