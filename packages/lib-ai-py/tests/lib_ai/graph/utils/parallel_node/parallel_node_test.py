import asyncio

from lib_shared.core.utils.base_model.base_model import BaseModel
from lib_shared.core.utils.field.field import Field

from lib_ai.graph.utils.graph_node.graph_node import GraphNode
from lib_ai.graph.utils.parallel_node.parallel_node import ParallelNode


class _State(BaseModel):
    items: list[str] = Field(default_factory=list)
    left: int = Field(default=0)
    right: int = Field(default=0)


class _LeftNode(GraphNode[_State]):
    name: str = "left"

    async def run(self, params: _State) -> _State:
        return params.clone(items=[*params.items, "left"], left=1)


class _RightNode(GraphNode[_State]):
    name: str = "right"

    async def run(self, params: _State) -> _State:
        return params.clone(items=[*params.items, "right"], right=2)


class _Tracker:
    def __init__(self) -> None:
        self.active = 0
        self.peak = 0


class _SlowNode(GraphNode[_State]):
    tracker: _Tracker = Field()

    async def run(self, params: _State) -> _State:
        self.tracker.active += 1
        self.tracker.peak = max(self.tracker.peak, self.tracker.active)
        await asyncio.sleep(0.01)
        self.tracker.active -= 1
        return params


def test_merges_only_what_each_branch_changed() -> None:
    node = ParallelNode[_State](name="parallel", nodes=[_LeftNode(), _RightNode()])
    result = asyncio.run(node.run(_State(items=["start"])))
    assert result.items == ["start", "left", "right"]
    assert result.left == 1
    assert result.right == 2


def test_custom_merger_overrides_default_merge() -> None:
    node = ParallelNode[_State](
        name="parallel",
        nodes=[_LeftNode(), _RightNode()],
        merger=lambda state, results: state.clone(left=len(results)),
    )
    result = asyncio.run(node.run(_State()))
    assert result.left == 2
    assert result.items == []


def test_max_parallel_limits_concurrency() -> None:
    tracker = _Tracker()
    nodes = [_SlowNode(name=f"slow_{i}", tracker=tracker) for i in range(4)]
    asyncio.run(ParallelNode[_State](name="parallel", nodes=nodes, max_parallel=2).run(_State()))
    assert tracker.peak == 2


def test_shared_semaphore_limits_across_nodes() -> None:
    tracker = _Tracker()
    semaphore = asyncio.Semaphore(1)
    first = ParallelNode[_State](
        name="first",
        nodes=[_SlowNode(name=f"a_{i}", tracker=tracker) for i in range(2)],
        semaphore=semaphore,
    )
    second = ParallelNode[_State](
        name="second",
        nodes=[_SlowNode(name=f"b_{i}", tracker=tracker) for i in range(2)],
        semaphore=semaphore,
    )

    async def _run() -> None:
        await asyncio.gather(first.run(_State()), second.run(_State()))

    asyncio.run(_run())
    assert tracker.peak == 1
