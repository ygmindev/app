import json
from typing import Any

from lib_quant.market import BaseTransport, PayloadFormat, RawPayload, TransportStatus


class MockTransport(BaseTransport):
    responses: dict[str, RawPayload]
    call_log: list[str] = []
    exploding: list[str] = []

    async def fetch(
        self,
        url: str,
        *,
        headers: dict[str, str] | None = None,
        format_hint: PayloadFormat = PayloadFormat.AUTO,
    ) -> RawPayload:
        self.call_log.append(url)
        if any(marker in url for marker in self.exploding):
            raise RuntimeError("transport blew up")
        if url not in self.responses:
            return RawPayload(
                url=url,
                transport_name="mock",
                status=TransportStatus.NETWORK_ERROR,
                error_message="down",
            )
        payload = self.responses[url]
        fmt = self.sniff_format(payload.text, payload.content_type, format_hint)
        return payload.clone(detected_format=fmt)


def json_payload(url: str, data: Any) -> RawPayload:
    return RawPayload(
        url=url,
        transport_name="mock",
        status=TransportStatus.SUCCESS,
        http_status=200,
        content_type="application/json",
        text=json.dumps(data),
    )


def html_payload(url: str, html: str) -> RawPayload:
    return RawPayload(
        url=url,
        transport_name="mock",
        status=TransportStatus.SUCCESS,
        http_status=200,
        content_type="text/html",
        text=html,
    )
