from collections.abc import AsyncIterator

from lib_shared.core.utils.base_model.base_model import BaseModel

from lib_ai.graph.utils.stream_event.stream_event import StreamEvent


class Streamable[TState: BaseModel](BaseModel):
    async def run(
        self,
        params: TState,
    ) -> TState:
        raise NotImplementedError(f"{type(self).__name__}.run is not implemented")

    async def stream(
        self,
        params: TState,
    ) -> AsyncIterator[TState | StreamEvent]:
        yield await self.run(params)
