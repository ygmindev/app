# template version: 1.0.0

import functools
import inspect
import time
from collections.abc import Awaitable, Callable
from typing import Any
from weakref import WeakSet

from langgraph.config import get_stream_writer
from langgraph.graph.state import CompiledStateGraph
from lib_shared.core.utils.base_model.base_model import BaseModel
from lib_shared.core.utils.field.field import Field

from lib_ai.agent.utils.closeable.closeable import Closeable, child_nodes
from lib_ai.agent.utils.streamable.streamable import Streamable
from lib_ai.graph.constants import ChildTopology
from lib_ai.graph.utils.compile_children_subgraph.compile_children_subgraph import (
    compile_children_subgraph,
)
from lib_ai.graph.utils.stream_event.constants import StreamEventType, StreamPhase
from lib_ai.graph.utils.stream_event.stream_event import StreamEvent

_LIFECYCLE_RUNS: WeakSet[Callable[..., Any]] = WeakSet()


class GraphNode[TState: BaseModel](Closeable, Streamable[TState]):
    """A graph step; every subclass `run` emits Started / Completed / Failed status events."""

    descriptions: list[str] = Field(default_factory=list)
    name: str = Field()
    nodes: list[Streamable] = Field(default_factory=list)

    def __init_subclass__(cls, **kwargs: Any) -> None:
        super().__init_subclass__(**kwargs)
        run = cls.__dict__.get("run")
        if run is None or run in _LIFECYCLE_RUNS or not inspect.iscoroutinefunction(run):
            return
        wrapped = _with_lifecycle(run)
        _LIFECYCLE_RUNS.add(wrapped)
        setattr(cls, "run", wrapped)  # noqa: B010

    @property
    def child_topology(self) -> ChildTopology | None:
        return None

    def compile_subgraph(
        self,
        state_type: type[BaseModel],
    ) -> CompiledStateGraph | None:
        if self.child_topology is None:
            return None
        return compile_children_subgraph(
            state_type=state_type,
            children=child_nodes(self),
            topology=self.child_topology,
        )

    def emit(
        self,
        *,
        data: dict[str, Any] | None = None,
        message: str | None = None,
        phase: StreamPhase | None = None,
        progress: float | None = None,
        type: StreamEventType = StreamEventType.STATUS,
    ) -> None:
        try:
            writer = get_stream_writer()
        except RuntimeError:
            return
        writer(
            StreamEvent(
                data=data,
                message=message,
                node=self.name,
                phase=phase,
                progress=progress,
                type=type,
            )
        )


def _with_lifecycle[TState: BaseModel](
    run: Callable[[GraphNode[TState], TState], Awaitable[TState]],
) -> Callable[[GraphNode[TState], TState], Awaitable[TState]]:
    @functools.wraps(run)
    async def run_with_lifecycle(
        self: GraphNode[TState],
        params: TState,
    ) -> TState:
        self.emit(message=f"{self.name} Started", phase=StreamPhase.STARTED)
        started = time.perf_counter()
        try:
            result = await run(self, params)
        except Exception as exc:
            elapsed_seconds = round(time.perf_counter() - started, 1)
            self.emit(
                data={"elapsed_seconds": elapsed_seconds, "error": str(exc)},
                message=f"{self.name} Failed ({elapsed_seconds}s)",
                phase=StreamPhase.FAILED,
            )
            raise
        elapsed_seconds = round(time.perf_counter() - started, 1)
        self.emit(
            data={"elapsed_seconds": elapsed_seconds},
            message=f"{self.name} Completed ({elapsed_seconds}s)",
            phase=StreamPhase.COMPLETED,
        )
        return result

    return run_with_lifecycle
