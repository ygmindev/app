# template version: 1.0.0

from collections.abc import Sequence
from typing import Any, cast

from langgraph.graph.state import END, START, CompiledStateGraph, StateGraph, StateNode
from lib_shared.core.utils.base_model.base_model import BaseModel

from lib_ai.graph.constants import ChildTopology


async def _structure_leaf(state: Any) -> Any:
    return state


def structure_node(
    node: Any,
    state_type: type[BaseModel],
) -> StateNode:
    """The node's nested structure graph if it is composite, else a no-op leaf."""
    compile_subgraph = getattr(node, "compile_subgraph", None)
    nested = compile_subgraph(state_type) if callable(compile_subgraph) else None
    return cast(StateNode, _structure_leaf if nested is None else nested)


def _unique_names(nodes: Sequence[Any]) -> list[str]:
    seen: dict[str, int] = {}
    names: list[str] = []
    for node in nodes:
        base = getattr(node, "name", None) or type(node).__name__
        seen[base] = seen.get(base, 0) + 1
        names.append(base if seen[base] == 1 else f"{base} ({seen[base]})")
    return names


def compile_children_subgraph(
    *,
    state_type: type[BaseModel],
    children: Sequence[Any],
    topology: ChildTopology,
) -> CompiledStateGraph | None:
    """Structure-only graph mirroring the child topology, for visualization."""
    if not children:
        return None

    graph = StateGraph(state_type)
    names = _unique_names(children)
    for child, name in zip(children, names, strict=True):
        graph.add_node(name, structure_node(child, state_type))

    match topology:
        case ChildTopology.SEQUENTIAL:
            for start, end in zip([START, *names], [*names, END], strict=True):
                graph.add_edge(start, end)
        case ChildTopology.PARALLEL:
            for name in names:
                graph.add_edge(START, name)
                graph.add_edge(name, END)
    return graph.compile()
