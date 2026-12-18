import asyncio

import pytest
from lib_shared.core.utils.base_model.base_model import BaseModel

from lib_ai.agent.utils.tool.tool import Tool


class _AddParams(BaseModel):
    a: int
    b: int


class _AddTool(Tool[_AddParams, str]):
    async def execute(self, params: _AddParams) -> str:
        return str(params.a + params.b)


def _tool() -> _AddTool:
    return _AddTool(name="add", input_type=_AddParams, descriptions=["Adds two numbers"])


def test_invoke_args_accepts_dict_and_model() -> None:
    tool = _tool()
    assert asyncio.run(tool.invoke_args({"a": 1, "b": 2})) == "3"
    assert asyncio.run(tool.invoke_args(_AddParams(a=2, b=2))) == "4"


def test_invalid_arguments_raise_value_error() -> None:
    with pytest.raises(ValueError, match="Invalid arguments for tool 'add'"):
        asyncio.run(_tool().invoke_args({"a": "x"}))


def test_sync_run_works_outside_event_loop() -> None:
    assert _tool()._run(a=1, b=1) == "2"


def test_sync_run_inside_event_loop_raises() -> None:
    async def _call() -> None:
        _tool()._run(a=1, b=1)

    with pytest.raises(RuntimeError, match="running event loop"):
        asyncio.run(_call())
