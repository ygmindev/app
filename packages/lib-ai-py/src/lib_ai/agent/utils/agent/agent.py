import asyncio
from collections.abc import AsyncIterator
from typing import Any, cast

from langgraph.types import interrupt
from lib_model.chat.message.constants import MessageRole
from lib_shared.core.utils.field.field import Field
from lib_shared.core.utils.private_field.private_field import PrivateField
from pydantic import ValidationError

from lib_ai.agent.utils.agent_state.agent_state import AgentState
from lib_ai.agent.utils.ai_message.ai_message import AIMessage, ToolCall
from lib_ai.agent.utils.skill.skill import Skill
from lib_ai.agent.utils.streamable.streamable import Streamable
from lib_ai.agent.utils.tool.tool import Tool
from lib_ai.graph.constants import GraphNodeType
from lib_ai.graph.utils.directed_acyclic_graph.directed_acyclic_graph import (
    DirectedAcyclicGraph,
)
from lib_ai.graph.utils.graph_edge.graph_edge import GraphEdge
from lib_ai.graph.utils.graph_node.graph_node import GraphNode
from lib_ai.graph.utils.stream_event.constants import StreamEventType
from lib_ai.graph.utils.stream_event.stream_event import StreamEvent
from lib_ai.model.llm.llm import Llm

_LLM_NODE = "llm"
_TOOLS_NODE = "tools"
_REJECTED_DECISIONS = (False, "reject", "denied")


class _LlmNode(GraphNode[AgentState]):
    name: str = _LLM_NODE
    llm: Llm = Field()
    system_message: AIMessage = Field()

    def _prompt(self, params: AgentState) -> list[AIMessage]:
        return [self.system_message, *params.messages]

    async def run(
        self,
        params: AgentState,
    ) -> AgentState:
        return params.clone(messages=[await self.llm.run(self._prompt(params))])

    async def stream(
        self,
        params: AgentState,
    ) -> AsyncIterator[AgentState | StreamEvent]:
        final: AIMessage | None = None
        async for chunk in self.llm.stream(self._prompt(params)):
            if chunk.delta:
                yield StreamEvent(
                    type=StreamEventType.DELTA,
                    node=self.name,
                    message=chunk.delta,
                    data={"delta": chunk.delta},
                )
            if chunk.message is not None:
                final = chunk.message
        yield params.clone(messages=[] if final is None else [final])


class _ToolsNode(GraphNode[AgentState]):
    name: str = _TOOLS_NODE
    tools: dict[str, Tool] = Field(default_factory=dict)

    @staticmethod
    def _reply(
        tool_call: ToolCall,
        text: str,
    ) -> AIMessage:
        return AIMessage(role=MessageRole.TOOL, text=text, current_tool_call=tool_call)

    async def _call(
        self,
        tool_call: ToolCall,
    ) -> AIMessage:
        tool = self.tools.get(tool_call.name)
        if tool is None:
            return self._reply(tool_call, f"Unknown tool: {tool_call.name}")
        if tool.requires_approval:
            decision = interrupt(
                {
                    "name": tool_call.name,
                    "params": tool_call.params,
                    "type": "tool_approval",
                }
            )
            if decision in _REJECTED_DECISIONS:
                return self._reply(tool_call, "Tool execution rejected")
        try:
            result = await tool.invoke_args(tool_call.params)
        except (ValidationError, TypeError, ValueError) as exc:
            return self._reply(tool_call, f"Tool '{tool_call.name}' failed: {exc}")
        except Exception as exc:
            return self._reply(tool_call, f"Tool '{tool_call.name}' failed: {type(exc).__name__}")
        return self._reply(tool_call, str(result))

    async def run(
        self,
        params: AgentState,
    ) -> AgentState:
        last = params.messages[-1] if params.messages else None
        if last is None or last.role != MessageRole.ASSISTANT or not last.tool_calls:
            return params.clone(messages=[])
        replies = await asyncio.gather(*(self._call(call) for call in last.tool_calls))
        return params.clone(messages=list(replies), tool_round=params.tool_round + 1)


class Agent[TState: AgentState](Streamable[TState]):
    descriptions: list[str] = Field(default_factory=list)
    initial_state: AgentState = Field(default_factory=AgentState)
    interrupt_before_tools: bool = Field(default=False)
    llm: Llm = Field(default_factory=Llm)
    max_tool_rounds: int = Field(default=10)
    name: str = Field(default="Agent")
    skills: list[Skill] | None = Field(default=None)
    tools: list[Tool] | None = Field(default=None)

    _graph: DirectedAcyclicGraph[AgentState] = PrivateField()

    def _tool_map(self) -> dict[str, Tool]:
        tools = [tool for skill in self.skills or [] for tool in skill.tools]
        return {tool.name: tool for tool in [*tools, *(self.tools or [])]}

    def _system_prompt(self) -> str:
        lines = [description.strip() for description in self.descriptions]
        if self.skills:
            lines += [
                "### SKILL USAGE RULES",
                "Identify which Skill is most relevant to the user's request before acting",
            ]
            for skill in self.skills:
                lines += ["-" * 10, *skill.descriptions]
        if self.tools:
            lines += ["### TOOL USAGE RULES", "Always prefer using a tool over guessing"]
            lines += [f"- '{tool.name}': {tool.description}" for tool in self.tools]
        return "\n".join(lines)

    def _route_after_llm(
        self,
        state: AgentState,
    ) -> str:
        if state.tool_round >= self.max_tool_rounds:
            return GraphNodeType.END
        last = state.messages[-1] if state.messages else None
        if last is not None and last.role == MessageRole.ASSISTANT and last.tool_calls:
            return _TOOLS_NODE
        return GraphNodeType.END

    def model_post_init(self, __context: Any) -> None:
        tools = self._tool_map()
        if tools:
            self.llm.bind_tools(list(tools.values()))

        system_message = AIMessage(role=MessageRole.SYSTEM, text=self._system_prompt())
        nodes: list[GraphNode] = [_LlmNode(llm=self.llm, system_message=system_message)]
        edges = [GraphEdge(start=GraphNodeType.START, end=_LLM_NODE)]
        if tools:
            nodes.append(_ToolsNode(tools=tools))
            edges += [
                GraphEdge(
                    start=_LLM_NODE,
                    end=self._route_after_llm,
                    mapping={_TOOLS_NODE: _TOOLS_NODE, GraphNodeType.END: GraphNodeType.END},
                ),
                GraphEdge(start=_TOOLS_NODE, end=_LLM_NODE),
            ]
        else:
            edges.append(GraphEdge(start=_LLM_NODE, end=GraphNodeType.END))

        self._graph = DirectedAcyclicGraph[AgentState](
            edges=edges,
            interrupt_before=[_TOOLS_NODE] if self.interrupt_before_tools else [],
            name=self.name,
            nodes=nodes,
            recursion_limit=max(25, self.max_tool_rounds * 2 + 5),
            state_type=type(self.initial_state),
        )

    @property
    def graph(self) -> DirectedAcyclicGraph[AgentState]:
        return self._graph

    async def run(
        self,
        params: TState,
    ) -> TState:
        return cast(TState, await self.graph.run(params))

    async def stream(
        self,
        params: TState,
    ) -> AsyncIterator[StreamEvent]:
        async for chunk in self.graph.stream(params):
            if isinstance(chunk, StreamEvent) and chunk.type == StreamEventType.DELTA:
                yield chunk
