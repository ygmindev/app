import asyncio
from typing import Any

from lib_shared.core.utils.base_model.base_model import BaseModel
from lib_shared.core.utils.field.field import Field

from lib_ai.graph.constants import GraphNodeType
from lib_ai.graph.utils.directed_acyclic_graph.directed_acyclic_graph import (
    DirectedAcyclicGraph,
)
from lib_ai.graph.utils.graph_edge.graph_edge import GraphEdge
from lib_ai.graph.utils.graph_node.graph_node import GraphNode
from lib_ai.graph.utils.parallel_node.parallel_node import ParallelNode
from lib_ai.graph.utils.stream_event.constants import StreamPhase
from lib_ai.graph.utils.stream_event.stream_event import StreamEvent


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


class _FailingNode(GraphNode[_CounterState]):
    name: str = "failing"

    async def run(self, params: _CounterState) -> _CounterState:
        raise RuntimeError("boom")


def _graph(nodes: list[GraphNode], edges: list[GraphEdge] | None = None) -> DirectedAcyclicGraph:
    return DirectedAcyclicGraph[_CounterState](
        edges=edges or [],
        nodes=nodes,
        state_type=_CounterState,
    )


async def _collect(graph: DirectedAcyclicGraph, state: BaseModel) -> list[Any]:
    return [chunk async for chunk in graph.stream(state)]


def test_conditional_edge_loops_until_router_ends() -> None:
    graph = _graph(
        nodes=[_IncrementNode()],
        edges=[
            GraphEdge(start=GraphNodeType.START, end="increment"),
            GraphEdge(
                start="increment",
                end=lambda state: GraphNodeType.END if state.count >= 3 else "increment",
                mapping={"increment": "increment", GraphNodeType.END: GraphNodeType.END},
            ),
        ],
    )
    result = asyncio.run(graph.run(_CounterState()))
    assert result.count == 3
    assert result.history == {"0": 0, "1": 1, "2": 2}


def test_nodes_without_edges_run_in_order() -> None:
    graph = _graph(nodes=[_IncrementNode(name="first"), _IncrementNode(name="second")])
    assert asyncio.run(graph.run(_CounterState())).count == 2


def test_stream_emits_node_lifecycle_events() -> None:
    chunks = asyncio.run(_collect(_graph(nodes=[_IncrementNode()]), _CounterState()))
    phases = [
        chunk.phase
        for chunk in chunks
        if isinstance(chunk, StreamEvent) and chunk.node == "increment"
    ]
    assert phases == [StreamPhase.STARTED, StreamPhase.COMPLETED]
    assert any(isinstance(chunk, _CounterState) and chunk.count == 1 for chunk in chunks)


def test_stream_emits_failed_event_and_reraises() -> None:
    graph = _graph(nodes=[_FailingNode()])
    events: list[StreamEvent] = []

    async def _run() -> None:
        async for chunk in graph.stream(_CounterState()):
            if isinstance(chunk, StreamEvent):
                events.append(chunk)

    try:
        asyncio.run(_run())
    except RuntimeError as exc:
        assert str(exc) == "boom"
    else:
        raise AssertionError("expected RuntimeError")
    assert events[-1].phase == StreamPhase.FAILED
    assert events[-1].data is not None and events[-1].data["error"] == "boom"


def test_draw_mermaid_includes_nested_children() -> None:
    parallel = ParallelNode[_CounterState](
        name="fan_out",
        nodes=[_IncrementNode(name="left"), _IncrementNode(name="right")],
    )
    diagram = _graph(nodes=[parallel]).draw_mermaid()
    assert "fan_out" in diagram
    assert "left" in diagram
    assert "right" in diagram


def test_nested_dag_runs_streams_and_visualizes() -> None:
    child = DirectedAcyclicGraph[_CounterState](
        name="inner",
        nodes=[_IncrementNode(name="step_a"), _IncrementNode(name="step_b")],
        state_type=_CounterState,
    )
    parent = DirectedAcyclicGraph[_CounterState](
        name="outer",
        nodes=[child, _IncrementNode(name="step_c")],
        state_type=_CounterState,
    )
    assert asyncio.run(parent.run(_CounterState())).count == 3

    chunks = asyncio.run(_collect(parent, _CounterState()))
    completed = [
        chunk.node
        for chunk in chunks
        if isinstance(chunk, StreamEvent) and chunk.phase == StreamPhase.COMPLETED
    ]
    assert completed == ["step_a", "step_b", "step_c"]
    assert any(isinstance(chunk, _CounterState) and chunk.count == 3 for chunk in chunks)

    diagram = parent.draw_mermaid()
    for label in ("inner", "step_a", "step_b", "step_c"):
        assert label in diagram
