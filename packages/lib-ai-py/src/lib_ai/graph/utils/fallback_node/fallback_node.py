from collections.abc import Callable

from lib_shared.core.utils.base_model.base_model import BaseModel
from lib_shared.core.utils.field.field import Field
from lib_shared.core.utils.logger.logger import logger

from lib_ai.agent.utils.chargeable.chargeable import Chargeable
from lib_ai.graph.constants import ChildTopology
from lib_ai.graph.utils.graph_node.graph_node import GraphNode


class FallbackNode[TState: BaseModel](Chargeable, GraphNode[TState]):
    """Tries `nodes` in order until one succeeds (and does not satisfy `should_fallback`).

    When `should_fallback` is `None`, only raised exceptions trigger the next node.
    When `should_fallback` is provided, a node that returns a state with
    `should_fallback(state) == True` also falls through to the next node.
    """

    name: str = Field(default="fallback")
    should_fallback: Callable[[TState], bool] | None = Field(default=None)

    @property
    def child_topology(self) -> ChildTopology:
        return ChildTopology.SEQUENTIAL

    async def run(
        self,
        params: TState,
    ) -> TState:
        if not self.nodes:
            return params

        last_exc: Exception | None = None
        last_state: TState | None = None
        total = len(self.nodes)

        for idx, node in enumerate(self.nodes, start=1):
            is_last = idx == total
            node_name = getattr(node, "name", type(node).__name__)
            try:
                state = await node.run(params)
            except Exception as exc:
                last_exc = exc
                if is_last:
                    raise
                logger.warn(
                    "%s: node %s failed (%d/%d), falling back: %s",
                    self.name,
                    node_name,
                    idx,
                    total,
                    exc,
                )
                continue

            last_state = state
            if self.should_fallback is None or not self.should_fallback(state):
                return state
            if not is_last:
                logger.info(
                    "%s: node %s triggered fallback (%d/%d)",
                    self.name,
                    node_name,
                    idx,
                    total,
                )

        if last_state is not None:
            return last_state
        assert last_exc is not None
        raise last_exc
