import asyncio
from typing import Any, cast

import httpx
from lib_shared.core.utils.base_model.base_model import BaseModel
from lib_shared.core.utils.field.field import Field
from lib_shared.http.utils.constants import HttpContentType, HttpMethod


class HttpClient[TType](BaseModel):
    base_url: str = ""
    headers: dict[str, str] = Field(default_factory=dict)
    timeout: float = 10
    follow_redirects: bool = False
    max_retries: int = 0
    backoff_seconds: float = 0.5
    transport: httpx.AsyncBaseTransport | None = Field(default=None)

    async def send(
        self,
        method: HttpMethod,
        url: str,
        params: dict[str, Any] | None = None,
        data: dict[str, Any] | None = None,
        json: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> httpx.Response:
        """Return the raw response without raising on HTTP error statuses.

        5xx responses and transport errors are retried up to `max_retries` times with
        exponential backoff; the last transport error is re-raised.
        """
        async with httpx.AsyncClient(
            timeout=self.timeout,
            follow_redirects=self.follow_redirects,
            transport=self.transport,
        ) as client:
            for attempt in range(self.max_retries + 1):
                is_last = attempt >= self.max_retries
                try:
                    response = await client.request(
                        method=method.name,
                        url=f"{self.base_url}{url}",
                        headers={**self.headers, **(headers or {})},
                        params=params,
                        data=data,
                        json=json,
                    )
                except httpx.TransportError:
                    if is_last:
                        raise
                else:
                    if response.status_code < 500 or is_last:
                        return response
                await asyncio.sleep(self.backoff_seconds * (2**attempt))
        raise RuntimeError("unreachable")

    async def request(
        self,
        method: HttpMethod,
        url: str,
        params: dict[str, Any] | None = None,
        data: dict[str, Any] | None = None,
        json: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        response_type: type[TType] | None = None,
        content_type: HttpContentType | None = HttpContentType.JSON,
    ) -> TType:
        response = await self.send(
            method,
            url,
            params=params,
            data=data,
            json=json,
            headers=headers,
        )
        response.raise_for_status()
        match content_type:
            case HttpContentType.JSON:
                return cast(TType, response.json())
            case _:
                return cast(TType, response.content)

    async def get(
        self,
        url: str,
        params: dict[str, Any] | None = None,
        response_type: type[TType] | None = None,
        **kwargs,
    ) -> TType:
        return await self.request(
            HttpMethod.GET,
            url,
            params=params,
            response_type=response_type,
            **kwargs,
        )

    async def post(
        self,
        url: str,
        json: dict[str, Any] | None = None,
        data: Any = None,
        response_type: type[TType] | None = None,
        **kwargs,
    ) -> TType:
        return await self.request(
            HttpMethod.POST,
            url,
            json=json,
            data=data,
            response_type=response_type,
            **kwargs,
        )

    async def put(
        self,
        url: str,
        json: dict[str, Any] | None = None,
        data: Any = None,
        response_type: type[TType] | None = None,
        **kwargs,
    ) -> TType:
        return await self.request(
            HttpMethod.PUT,
            url,
            json=json,
            data=data,
            response_type=response_type,
            **kwargs,
        )

    async def delete(
        self,
        url: str,
        response_type: type[TType] | None = None,
        **kwargs,
    ) -> TType:
        return await self.request(
            HttpMethod.DELETE,
            url,
            response_type=response_type,
            **kwargs,
        )


http_client = HttpClient()
