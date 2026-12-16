import asyncio

import httpx
import pytest

from lib_shared.http.utils.constants import HttpMethod
from lib_shared.http.utils.http_client.http_client import HttpClient


def _client(handler, **kwargs) -> HttpClient:
    return HttpClient(
        transport=httpx.MockTransport(handler), backoff_seconds=0.0, **kwargs
    )


def test_get_send_and_header_merging() -> None:
    seen: dict[str, str] = {}

    def ok(request: httpx.Request) -> httpx.Response:
        seen.update(request.headers)
        return httpx.Response(200, json={"ok": True})

    client = _client(ok, headers={"x-base": "1"})
    assert asyncio.run(client.get("https://example.com/x", headers={"x-extra": "2"})) == {
        "ok": True
    }
    assert seen["x-base"] == "1" and seen["x-extra"] == "2"

    denied = _client(lambda r: httpx.Response(403, text="denied"))
    with pytest.raises(httpx.HTTPStatusError):
        asyncio.run(denied.get("https://example.com/x"))
    resp = asyncio.run(denied.send(HttpMethod.GET, "https://example.com/x"))
    assert (resp.status_code, resp.text) == (403, "denied")


def test_send_retries_server_and_transport_errors() -> None:
    calls = 0

    def flaky(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return httpx.Response(503 if calls < 3 else 200, text="ok")

    resp = asyncio.run(
        _client(flaky, max_retries=2).send(HttpMethod.GET, "https://example.com/x")
    )
    assert (resp.status_code, calls) == (200, 3)

    exhausted = _client(lambda r: httpx.Response(500), max_retries=1)
    assert asyncio.run(exhausted.send(HttpMethod.GET, "https://example.com/x")).status_code == 500

    err_calls = 0

    def boom(request: httpx.Request) -> httpx.Response:
        nonlocal err_calls
        err_calls += 1
        raise httpx.ConnectError("boom", request=request)

    with pytest.raises(httpx.ConnectError):
        asyncio.run(
            _client(boom, max_retries=2).send(HttpMethod.GET, "https://example.com/x")
        )
    assert err_calls == 3
