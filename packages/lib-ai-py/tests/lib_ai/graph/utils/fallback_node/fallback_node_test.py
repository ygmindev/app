import asyncio

import pytest
from lib_shared.core.utils.base_model.base_model import BaseModel
from lib_shared.core.utils.field.field import Field

from lib_ai.graph.utils.fallback_node.fallback_node import FallbackNode
from lib_ai.graph.utils.graph_node.graph_node import GraphNode


class _State(BaseModel):
    value: str = Field(default="")
    calls: list[str] = Field(default_factory=list)


class _Return(GraphNode[_State]):
    output: str = Field()

    async def run(self, params: _State) -> _State:
        return params.clone(value=self.output, calls=[*params.calls, self.name])


class _Fail(GraphNode[_State]):
    async def run(self, params: _State) -> _State:
        raise RuntimeError(f"{self.name} boom")


def test_fallback_node_behavior() -> None:
    out = asyncio.run(
        FallbackNode[_State](
            nodes=[_Return(name="a", output="ok"), _Return(name="b", output="backup")]
        ).run(_State())
    )
    assert (out.value, out.calls) == ("ok", ["a"])

    recovered = asyncio.run(
        FallbackNode[_State](nodes=[_Fail(name="a"), _Return(name="b", output="ok")]).run(_State())
    )
    assert (recovered.value, recovered.calls) == ("ok", ["b"])

    pred = asyncio.run(
        FallbackNode[_State](
            nodes=[_Return(name="a", output=""), _Return(name="b", output="filled")],
            should_fallback=lambda s: not s.value,
        ).run(_State())
    )
    assert (pred.value, pred.calls) == ("filled", ["b"])

    with pytest.raises(RuntimeError, match="b boom"):
        asyncio.run(FallbackNode[_State](nodes=[_Fail(name="a"), _Fail(name="b")]).run(_State()))
