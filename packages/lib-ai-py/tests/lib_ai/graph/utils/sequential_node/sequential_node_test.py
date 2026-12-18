import asyncio

from lib_shared.core.utils.base_model.base_model import BaseModel
from lib_shared.core.utils.field.field import Field

from lib_ai.graph.utils.graph_node.graph_node import GraphNode
from lib_ai.graph.utils.sequential_node.sequential_node import SequentialNode


class _State(BaseModel):
    trail: list[str] = Field(default_factory=list)


class _StepNode(GraphNode[_State]):
    async def run(self, params: _State) -> _State:
        return params.clone(trail=[*params.trail, self.name])


def test_runs_children_in_order() -> None:
    node = SequentialNode[_State](nodes=[_StepNode(name="a"), _StepNode(name="b")])
    result = asyncio.run(node.run(_State()))
    assert result.trail == ["a", "b"]


def test_empty_sequence_returns_input() -> None:
    state = _State(trail=["x"])
    assert asyncio.run(SequentialNode[_State]().run(state)).trail == ["x"]
