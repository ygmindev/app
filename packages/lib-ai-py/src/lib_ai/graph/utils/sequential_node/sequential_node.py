# template version: 1.0.0

from lib_shared.core.utils.base_model.base_model import BaseModel
from lib_shared.core.utils.field.field import Field

from lib_ai.agent.utils.chargeable.chargeable import Chargeable
from lib_ai.graph.constants import ChildTopology
from lib_ai.graph.utils.graph_node.graph_node import GraphNode


class SequentialNode[TState: BaseModel](Chargeable, GraphNode[TState]):
    """Runs `nodes` in order, threading the state through each."""

    name: str = Field(default="sequential")

    @property
    def child_topology(self) -> ChildTopology:
        return ChildTopology.SEQUENTIAL

    async def run(
        self,
        params: TState,
    ) -> TState:
        state = params
        for node in self.nodes:
            state = await node.run(state)
        return state
