from typing import Callable, Generic, Type, TypeVar, cast

import attr

from lib_shared.core.utils.merge import merge
from lib_shared.database.utils.data_loader import DataLoader
from lib_shared.database.utils.data_loader.data_loader import (
    DataLoaderParams,
    TType,
)
from lib_shared.http.utils.constants import HttpContentType, HttpMethod
from lib_shared.http.utils.http_client.http_client import http_client

TResponse = TypeVar("TResponse")


@attr.s(auto_attribs=True, kw_only=True)
class ApiDataLoaderParams(DataLoaderParams[TType], Generic[TType, TResponse]):
    uri: str
    transformer: Callable[[TResponse], list[TType]]
    response: Type[TResponse] | None = None
    method: HttpMethod | None = HttpMethod.GET
    content_type: HttpContentType | None = HttpContentType.JSON
    headers: dict | None = {}
    params: dict | None = {}


class ApiDataLoader(DataLoader, Generic[TType]):
    def __init__(
        self,
        params: ApiDataLoaderParams,
    ) -> None:
        super().__init__(params)
        self._params = params

    async def load(
        self,
    ) -> list[TType]:
        content_type = self._params.content_type or HttpContentType.JSON
        result = await http_client.get(
            self._params.uri,
            response_type=self._params.response,
            content_type=content_type,
            params=self._params.params,
            headers=merge(
                {
                    "Accept-Encoding": "gzip, deflate, br, zstd",
                    "Content-Type": content_type.value,
                    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36",
                },
                self._params.headers or {},
            ),
        )
        data = cast(list[TType], self._params.transformer(result))
        return list(map(lambda v: self._params.resource(**v), data))
