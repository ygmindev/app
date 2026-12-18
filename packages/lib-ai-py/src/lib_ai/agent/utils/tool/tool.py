# template version: 1.0.0

import asyncio
from typing import Any

from langchain_core.tools import BaseTool
from lib_shared.core.utils.base_model.base_model import BaseModel
from lib_shared.core.utils.field.field import Field
from pydantic import ValidationError


class Tool[TParams: BaseModel, TResult = str](BaseTool):
    input_type: type[TParams]
    name: str = Field(default="")
    description: str = Field(default="")
    requires_approval: bool = Field(default=False)

    def __init__(
        self,
        input_type: type[TParams],
        descriptions: list[str] | None = None,
        **kwargs: Any,
    ) -> None:
        super().__init__(
            **kwargs,
            input_type=input_type,
            args_schema=input_type,
            description="\n".join(descriptions or []),
        )

    async def execute(
        self,
        params: TParams,
    ) -> TResult:
        raise NotImplementedError(f"{type(self).__name__}.execute is not implemented")

    async def invoke_args(
        self,
        params: dict[str, Any] | TParams,
    ) -> TResult:
        if isinstance(params, dict):
            return await self._arun(**params)
        return await self.execute(params)

    def _run(
        self,
        **kwargs: Any,
    ) -> TResult:
        try:
            asyncio.get_running_loop()
        except RuntimeError:
            return asyncio.run(self._arun(**kwargs))
        raise RuntimeError(
            "Synchronous tool invocation is not supported inside a running event loop; "
            "use ainvoke / invoke_args instead"
        )

    async def _arun(
        self,
        **kwargs: Any,
    ) -> TResult:
        try:
            params = self.input_type(**kwargs)
        except ValidationError as exc:
            raise ValueError(f"Invalid arguments for tool '{self.name}': {exc}") from exc
        return await self.execute(params)
