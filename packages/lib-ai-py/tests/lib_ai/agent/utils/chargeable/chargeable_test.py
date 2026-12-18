from lib_shared.core.utils.base_model.base_model import BaseModel
from lib_shared.core.utils.field.field import Field

from lib_ai.agent.utils.chargeable.chargeable import Chargeable
from lib_ai.graph.utils.graph_node.graph_node import GraphNode
from lib_ai.graph.utils.parallel_node.parallel_node import ParallelNode
from lib_ai.graph.utils.sequential_node.sequential_node import SequentialNode


class _State(BaseModel):
    pass


class _Leaf(Chargeable, GraphNode[_State]):
    leaf_cost: float | None = Field(default=None)
    leaf_input_tokens: int = Field(default=0)
    leaf_output_tokens: int = Field(default=0)
    name: str = Field(default="leaf")
    was_reset: bool = Field(default=False)

    @property
    def input_tokens(self) -> int:
        return self.leaf_input_tokens

    @property
    def output_tokens(self) -> int:
        return self.leaf_output_tokens

    @property
    def cost(self) -> float | None:
        return self.leaf_cost

    def reset(self) -> None:
        self.was_reset = True


def _leaf(input_tokens: int, output_tokens: int, cost: float | None) -> _Leaf:
    return _Leaf(leaf_cost=cost, leaf_input_tokens=input_tokens, leaf_output_tokens=output_tokens)


def test_aggregates_tokens_and_cost_across_nested_nodes() -> None:
    first, second, third = _leaf(1, 2, 0.5), _leaf(3, 4, 0.25), _leaf(5, 6, 1.0)
    root = SequentialNode[_State](nodes=[ParallelNode[_State](nodes=[first, second]), third])
    assert root.chargeable_nodes == [first, second, third]
    assert root.input_tokens == 9
    assert root.output_tokens == 12
    assert root.total_tokens == 21
    assert root.cost == 1.75


def test_cost_is_none_when_any_leaf_has_no_price() -> None:
    root = SequentialNode[_State](nodes=[_leaf(1, 1, 0.5), _leaf(1, 1, None)])
    assert root.cost is None


def test_reset_reaches_every_leaf() -> None:
    leaves = [_leaf(1, 1, 0.0), _leaf(1, 1, 0.0)]
    SequentialNode[_State](nodes=[ParallelNode[_State](nodes=leaves)]).reset()
    assert all(leaf.was_reset for leaf in leaves)
