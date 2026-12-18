# template version: 1.0.0

from collections.abc import Callable
from typing import Annotated, Any

from annotated_types import Ge
from lib_shared.core.utils.base_model.base_model import BaseModel
from lib_shared.core.utils.field.field import Field
from lib_shared.core.utils.logger.logger import logger
from pydantic import SkipValidation

from lib_ai.agent.utils.chargeable.chargeable import Chargeable
from lib_ai.graph.constants import ChildTopology
from lib_ai.graph.utils.graph_node.graph_node import GraphNode


class RetryNode[TState: BaseModel, TNode: GraphNode[Any]](Chargeable, GraphNode[TState]):
    """Runs `node` up to `max_attempts` times while `should_retry` holds.

    States with a `retry_attempt` field receive the 1-based attempt number.
    """

    before_retry: Callable[[TNode, TState], TState] = Field(default=lambda node, state: state)
    max_attempts: Annotated[int, Ge(1)] = Field(default=2)
    name: str = Field(default="retry")
    node: SkipValidation[TNode] = Field()
    should_retry: Callable[[TNode, TState], bool] = Field(default=lambda node, state: True)

    @property
    def child_topology(self) -> ChildTopology:
        return ChildTopology.SEQUENTIAL

    async def run(
        self,
        params: TState,
    ) -> TState:
        state = params
        for attempt in range(1, self.max_attempts + 1):
            if "retry_attempt" in type(state).model_fields:
                state = state.clone(retry_attempt=attempt)
            logger.info("%s: attempt %d/%d", self.node.name, attempt, self.max_attempts)
            state = await self.node.run(state)
            if attempt == self.max_attempts or not self.should_retry(self.node, state):
                break
            state = self.before_retry(self.node, state)
        return state
