from collections.abc import AsyncIterator

from lib_model.chat.message.constants import MessageRole
from lib_shared.core.utils.field.field import Field

from lib_ai.agent.utils.agent.agent import Agent
from lib_ai.agent.utils.agent_state.agent_state import AgentState
from lib_ai.agent.utils.ai_message.ai_message import AIMessage
from lib_ai.graph.utils.graph_node.graph_node import GraphNode
from lib_ai.graph.utils.stream_event.constants import StreamEventType
from lib_ai.graph.utils.stream_event.stream_event import StreamEvent


class AgentNode[TState: AgentState](GraphNode[TState]):
    """Runs `agent` as a graph step, returning only the messages it added."""

    agent: Agent = Field()
    prompt: str | None = Field(default=None)

    def _inner_state(
        self,
        params: TState,
    ) -> TState:
        if not self.prompt:
            return params
        prompt = AIMessage(role=MessageRole.USER, text=self.prompt)
        return params.clone(messages=[*params.messages, prompt])

    async def run(
        self,
        params: TState,
    ) -> TState:
        result = await self.agent.run(self._inner_state(params))
        return params.clone(messages=result.messages[len(params.messages) :])

    async def stream(
        self,
        params: TState,
    ) -> AsyncIterator[TState | StreamEvent]:
        new_messages: list[AIMessage] = []
        async for chunk in self.agent.graph.stream(self._inner_state(params)):
            if isinstance(chunk, StreamEvent) and chunk.type == StreamEventType.DELTA:
                yield chunk
            elif isinstance(chunk, AgentState) and chunk.messages:
                new_messages.extend(chunk.messages)
        yield params.clone(messages=new_messages)
