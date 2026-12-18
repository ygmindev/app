# template version: 1.0.0

import asyncio
from collections.abc import Callable
from contextlib import AbstractAsyncContextManager, nullcontext
from typing import Annotated, Any

from annotated_types import Ge
from lib_shared.core.utils.base_model.base_model import BaseModel
from lib_shared.core.utils.field.field import Field
from lib_shared.core.utils.merge.constants import MergeStrategy
from lib_shared.core.utils.merge.merge import merge

from lib_ai.agent.utils.chargeable.chargeable import Chargeable
from lib_ai.agent.utils.streamable.streamable import Streamable
from lib_ai.graph.constants import ChildTopology
from lib_ai.graph.utils.graph_node.graph_node import GraphNode


class ParallelNode[TState: BaseModel](Chargeable, GraphNode[TState]):
    """Runs `nodes` concurrently on clones of the state and merges what each branch changed.

    Pass a shared `semaphore` to cap concurrency across several parallel nodes.
    """

    max_parallel: Annotated[int, Ge(1)] | None = Field(default=None)
    merge_strategy: MergeStrategy | None = Field(default=MergeStrategy.DEEP_APPEND)
    merger: Callable[[TState, list[TState]], TState] | None = Field(default=None)
    name: str = Field(default="parallel")
    semaphore: asyncio.Semaphore | None = Field(default=None)

    @property
    def child_topology(self) -> ChildTopology:
        return ChildTopology.PARALLEL

    def merge_results(
        self,
        state: TState,
        results: list[TState],
    ) -> TState:
        if self.merger is not None:
            return self.merger(state, results)
        merged = state
        for result in results:
            if updates := self._branch_delta(state, merged, result):
                merged = merged.clone(**updates)
        return merged

    def _branch_delta(
        self,
        baseline: TState,
        merged: TState,
        result: TState,
    ) -> dict[str, Any]:
        # Only what a branch changed relative to the shared input is merged, so
        # untouched fields in one branch never overwrite another branch's updates.
        updates: dict[str, Any] = {}
        for key, value in result:
            if not hasattr(baseline, key):
                updates[key] = value
                continue
            base_value = getattr(baseline, key)
            if value is base_value or value == base_value:
                continue
            if (
                isinstance(base_value, list)
                and isinstance(value, list)
                and self.merge_strategy in (MergeStrategy.DEEP_APPEND, MergeStrategy.DEEP_PREPEND)
            ):
                current = getattr(merged, key)
                list_update = self._merge_list_delta(
                    base_value,
                    current if isinstance(current, list) else list(base_value),
                    value,
                    self.merge_strategy,
                )
                if list_update is not None:
                    updates[key] = list_update
                continue
            updates[key] = value
        return updates

    @staticmethod
    def _merge_list_delta(
        baseline: list[Any],
        current: list[Any],
        branch: list[Any],
        strategy: MergeStrategy,
    ) -> list[Any] | None:
        base_length = len(baseline)
        merged = list(current)
        offset = (
            len(merged) - base_length
            if strategy == MergeStrategy.DEEP_PREPEND and len(merged) > base_length
            else 0
        )
        changed = False
        for index, item in enumerate(branch[:base_length]):
            if item is baseline[index] or item == baseline[index]:
                continue
            changed = True
            target = index + offset
            if target >= len(merged):
                merged.append(item)
            elif isinstance(merged[target], dict) and isinstance(item, dict):
                merged[target] = merge([merged[target], item], MergeStrategy.DEEP)
            else:
                merged[target] = item

        if suffix := branch[base_length:]:
            changed = True
            merged = (
                [*suffix, *merged] if strategy == MergeStrategy.DEEP_PREPEND else [*merged, *suffix]
            )
        return merged if changed else None

    def _limiter(self) -> AbstractAsyncContextManager[Any]:
        if self.semaphore is not None:
            return self.semaphore
        if self.max_parallel is not None:
            return asyncio.Semaphore(self.max_parallel)
        return nullcontext()

    async def run(
        self,
        params: TState,
    ) -> TState:
        if not self.nodes:
            return params
        limiter = self._limiter()

        async def _run_branch(node: Streamable[TState]) -> TState:
            async with limiter:
                return await node.run(params.clone())

        results = await asyncio.gather(*(_run_branch(node) for node in self.nodes))
        return self.merge_results(params, list(results))
