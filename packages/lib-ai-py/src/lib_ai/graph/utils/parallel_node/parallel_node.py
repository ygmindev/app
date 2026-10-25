# template version: 1.0.0


import asyncio
from collections.abc import Callable
from typing import AsyncIterable

from lib_shared.core.utils.base_model.base_model import BaseModel
from lib_shared.core.utils.field.field import Field
from lib_shared.core.utils.merge.constants import MergeStrategy

from lib_ai.graph.utils.graph_node import GraphNode


class ParallelNode[TState: BaseModel](
    GraphNode[TState],
):
    nodes: list[GraphNode] = Field(default_factory=list)
    merge_strategy: MergeStrategy | None = Field(default=MergeStrategy.DEEP_APPEND)
    merger: Callable[[TState, list[TState]], TState] | None = Field(default=None)

    def merge_results(
        self,
        state: TState,
        results: list[TState],
    ) -> TState:
        if self.merger is not None:
            return self.merger(state, results)

        merged = state
        for result in results:
            merged = merged.update(result, merge_strategy=self.merge_strategy)
        return merged

    async def run(
        self,
        params: TState,
    ) -> TState:
        if not self.nodes:
            return params
        copies = [params.clone() for _ in self.nodes]
        results = list(
            await asyncio.gather(
                *[node.run(copy) for node, copy in zip(self.nodes, copies, strict=True)]
            )
        )
        return self.merge_results(params, results)

    async def stream(
        self,
        params: TState,
    ) -> AsyncIterable[TState]:
        yield await self.run(params)
