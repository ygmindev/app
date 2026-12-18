import asyncio

from lib_shared.core.utils.base_model.base_model import BaseModel
from lib_shared.core.utils.field.field import Field

from lib_ai.graph.utils.graph_node.graph_node import GraphNode
from lib_ai.graph.utils.retry_node.retry_node import RetryNode


class _State(BaseModel):
    attempts: int = Field(default=0)
    retry_attempt: int = Field(default=0)
    hint: str | None = Field(default=None)


class _CountingNode(GraphNode[_State]):
    name: str = "counting"

    async def run(self, params: _State) -> _State:
        return params.clone(attempts=params.attempts + 1)


def test_retries_until_should_retry_is_false() -> None:
    node = RetryNode[_State, _CountingNode](
        node=_CountingNode(),
        max_attempts=5,
        should_retry=lambda node, state: state.attempts < 3,
    )
    result = asyncio.run(node.run(_State()))
    assert result.attempts == 3
    assert result.retry_attempt == 3


def test_stops_at_max_attempts() -> None:
    node = RetryNode[_State, _CountingNode](node=_CountingNode(), max_attempts=2)
    result = asyncio.run(node.run(_State()))
    assert result.attempts == 2


def test_before_retry_updates_state_between_attempts() -> None:
    node = RetryNode[_State, _CountingNode](
        node=_CountingNode(),
        max_attempts=2,
        before_retry=lambda node, state: state.clone(hint=f"after {state.attempts}"),
    )
    result = asyncio.run(node.run(_State()))
    assert result.hint == "after 1"
    assert result.attempts == 2
