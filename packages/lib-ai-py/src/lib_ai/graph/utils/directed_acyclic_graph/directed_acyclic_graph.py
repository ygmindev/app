# template version: 1.0.0

import asyncio
from collections.abc import AsyncIterator, Awaitable, Callable, Hashable
from typing import Any, cast
from uuid import uuid4

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.config import get_stream_writer
from langgraph.graph.state import (
    END,
    START,
    CompiledStateGraph,
    RunnableConfig,
    StateGraph,
    StateNode,
)
from lib_shared.core.utils.base_model.base_model import BaseModel
from lib_shared.core.utils.field.field import Field
from lib_shared.core.utils.private_field.private_field import PrivateField
from pydantic import ValidationError

from lib_ai.agent.utils.chargeable.chargeable import Chargeable
from lib_ai.agent.utils.streamable.streamable import Streamable
from lib_ai.graph.constants import GraphNodeType
from lib_ai.graph.utils.compile_children_subgraph.compile_children_subgraph import (
    structure_node,
)
from lib_ai.graph.utils.graph_edge.graph_edge import GraphEdge
from lib_ai.graph.utils.graph_node.graph_node import GraphNode
from lib_ai.graph.utils.stream_event.stream_event import StreamEvent


def _graph_node_name(name: GraphNodeType | str) -> str:
    match name:
        case GraphNodeType.START:
            return START
        case GraphNodeType.END:
            return END
        case _:
            return name


def _router[TState: BaseModel](route: Callable[[TState], str]) -> Callable[[TState], str]:
    return lambda state: _graph_node_name(route(state))


class DirectedAcyclicGraph[TState: BaseModel](Chargeable, GraphNode[TState]):
    """LangGraph state graph over `nodes`; without `edges` the nodes run in order."""

    checkpointer: BaseCheckpointSaver | None = Field(default=None)
    edges: list[GraphEdge] = Field(default_factory=list)
    interrupt_before: list[str] = Field(default_factory=list)
    name: str = Field(default="dag")
    recursion_limit: int = Field(default=25)
    state_type: type[TState] = Field()

    _graph: CompiledStateGraph = PrivateField()
    _structure_graph: CompiledStateGraph | None = PrivateField(default=None)

    def model_post_init(self, __context: Any) -> None:
        super().model_post_init(__context)
        self._graph = self._compile_execution_graph()

    @property
    def graph(self) -> CompiledStateGraph:
        return self._graph

    @property
    def structure_graph(self) -> CompiledStateGraph:
        if self._structure_graph is None:
            self._structure_graph = self._compile_structure_graph()
        return self._structure_graph

    def compile_subgraph(
        self,
        state_type: type[BaseModel],
    ) -> CompiledStateGraph | None:
        return self.structure_graph if self.nodes else None

    def _normalized_edges(self) -> list[GraphEdge]:
        names = [getattr(node, "name", type(node).__name__) for node in self.nodes]
        if not self.edges:
            return [
                GraphEdge(start=start, end=end)
                for start, end in zip(
                    [GraphNodeType.START, *names], [*names, GraphNodeType.END], strict=True
                )
            ]

        edges = list(self.edges)
        if names and not any(edge.start == GraphNodeType.START for edge in edges):
            edges.insert(0, GraphEdge(start=GraphNodeType.START, end=names[0]))
        has_end = any(
            edge.end == GraphNodeType.END
            or (edge.mapping is not None and GraphNodeType.END in edge.mapping.values())
            for edge in edges
        )
        if names and not has_end and all(edge.start != names[-1] for edge in edges):
            edges.append(GraphEdge(start=names[-1], end=GraphNodeType.END))
        return edges

    def _wire_edges(self, graph: StateGraph) -> None:
        for edge in self._normalized_edges():
            start = _graph_node_name(edge.start)
            end = edge.end
            if isinstance(end, str):
                graph.add_edge(start, _graph_node_name(end))
                continue
            mapping: dict[Hashable, str] | None = None
            if edge.mapping:
                mapping = {
                    _graph_node_name(key): _graph_node_name(value)
                    for key, value in edge.mapping.items()
                }
            graph.add_conditional_edges(start, _router(end), mapping)

    @staticmethod
    def _wrap_node(
        node: Streamable,
    ) -> Callable[[TState, RunnableConfig], Awaitable[TState]]:
        async def _wrapped(
            state: TState,
            config: RunnableConfig,
        ) -> TState:
            if not config.get("configurable", {}).get("streaming"):
                return await node.run(state)
            writer = get_stream_writer()
            final_state = state
            async for chunk in node.stream(state):
                if isinstance(chunk, type(state)):
                    final_state = chunk
                writer(chunk)
            return final_state

        return _wrapped

    def _compile_execution_graph(self) -> CompiledStateGraph:
        graph = StateGraph(self.state_type)
        for node in self.nodes:
            node_name = getattr(node, "name", type(node).__name__)
            graph.add_node(node_name, cast(StateNode, self._wrap_node(node)))
        self._wire_edges(graph)
        return graph.compile(
            checkpointer=self.checkpointer or InMemorySaver(),
            interrupt_before=self.interrupt_before or None,
        )

    def _compile_structure_graph(self) -> CompiledStateGraph:
        graph = StateGraph(self.state_type)
        for node in self.nodes:
            node_name = getattr(node, "name", type(node).__name__)
            graph.add_node(node_name, structure_node(node, self.state_type))
        self._wire_edges(graph)
        return graph.compile()

    def _run_config(
        self,
        params: TState,
        *,
        streaming: bool,
    ) -> RunnableConfig:
        return RunnableConfig(
            configurable={
                "streaming": streaming,
                "thread_id": getattr(params, "thread_id", None) or str(uuid4()),
            },
            recursion_limit=self.recursion_limit,
        )

    async def run(
        self,
        params: TState,
    ) -> TState:
        result = await self.graph.ainvoke(params, config=self._run_config(params, streaming=False))
        return result if isinstance(result, type(params)) else type(params).model_validate(result)

    async def stream(
        self,
        params: TState,
    ) -> AsyncIterator[TState | StreamEvent]:
        state_type = type(params)
        async for event in self.graph.astream(
            params,
            config=self._run_config(params, streaming=True),
            stream_mode=["custom"],
            subgraphs=True,
        ):
            data = event[-1] if isinstance(event, tuple) else event
            if (stream_event := StreamEvent.from_chunk(data)) is not None:
                yield stream_event
            elif isinstance(data, state_type):
                yield data
            elif isinstance(data, dict):
                try:
                    yield state_type.model_validate(data)
                except ValidationError:
                    continue

    def draw_mermaid(self, *, xray: bool | int = True) -> str:
        return self.structure_graph.get_graph(xray=xray).draw_mermaid()

    async def visualize(
        self,
        filepath: str,
        *,
        xray: bool | int = True,
    ) -> None:
        graph = self.structure_graph.get_graph(xray=xray)
        await asyncio.to_thread(graph.draw_mermaid_png, output_file_path=filepath)
