import asyncio

from lib_shared.core.utils.base_model.base_model import BaseModel
from lib_shared.core.utils.field.field import Field

from lib_ai.graph.constants import GraphNodeType
from lib_ai.graph.utils.directed_acyclic_graph.directed_acyclic_graph import (
    DirectedAcyclicGraph,
)
from lib_ai.graph.utils.graph_edge.graph_edge import GraphEdge
from lib_ai.graph.utils.graph_node.graph_node import GraphNode


class _CounterState(BaseModel):
    count: int = Field(default=0)
    history: dict[str, int] = Field(default_factory=dict)


class _IncrementNode(GraphNode[_CounterState]):
    name: str = "increment"

    async def run(self, params: _CounterState) -> _CounterState:
        return params.clone(
            count=params.count + 1,
            history={**params.history, str(params.count): params.count},
        )


class _LoopGraph(DirectedAcyclicGraph[_CounterState]):
    @property
    def nodes(self) -> list[GraphNode]:
        return [_IncrementNode()]

    @property
    def edges(self) -> list[GraphEdge]:
        return [
            GraphEdge(start=GraphNodeType.START, end="increment"),
            GraphEdge(
                start="increment",
                end=lambda s: GraphNodeType.END if s.count >= 3 else "increment",
                mapping={
                    "increment": "increment",
                    GraphNodeType.END: GraphNodeType.END,
                },
            ),
        ]


def test_shared_base_model_state_runs_with_default_checkpointer() -> None:
    result = asyncio.run(_LoopGraph(state_type=_CounterState).run(_CounterState()))
    assert result.count == 3
    assert result.history == {"0": 0, "1": 1, "2": 2}
