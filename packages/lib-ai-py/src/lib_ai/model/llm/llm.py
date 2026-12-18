import contextlib
import ssl
from collections.abc import AsyncGenerator, AsyncIterator
from typing import Any, cast

import httpx
import tiktoken
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessageChunk, BaseMessage
from langchain_openai import ChatOpenAI
from lib_model.chat.message.constants import MessageRole
from lib_shared.core.utils.base_model.base_model import BaseModel
from lib_shared.core.utils.field.field import Field
from lib_shared.core.utils.get_env.get_env import get_env
from lib_shared.core.utils.logger.logger import logger
from lib_shared.core.utils.private_field.private_field import PrivateField

from lib_ai.agent.utils.ai_message.ai_message import AIMessage
from lib_ai.agent.utils.closeable.closeable import Closeable
from lib_ai.agent.utils.tool.tool import Tool
from lib_ai.model.llm.constants import (
    LITELLM_COST_HEADER,
    LLM_DEFAULT_TEMPERATURE_ONLY,
    LLM_NAME,
    LLM_PROVIDER,
    LLM_PROVIDER_BASE_URL,
    LLM_PROVIDER_MODEL,
    LLM_PROVIDER_SECRET_ENV,
)


def _ssl_verify() -> ssl.SSLContext | bool:
    cafile = get_env("SSL_CERT_FILE") or get_env("REQUESTS_CA_BUNDLE") or get_env("AWS_CA_BUNDLE")
    return ssl.create_default_context(cafile=cafile) if cafile else True


async def _log_error_response(response: httpx.Response) -> None:
    if response.status_code >= 400:
        await response.aread()
        logger.error(
            "llm_http_error status=%s url=%s body=%s",
            response.status_code,
            response.request.url,
            response.text,
        )


def _chunk_text(chunk: AIMessageChunk) -> str:
    content = chunk.content
    if isinstance(content, str):
        return content
    return "".join(
        item if isinstance(item, str) else str(item.get("text") or "")
        for item in content
        if isinstance(item, str) or item.get("type") == "text"
    )


class LlmChunk(BaseModel):
    delta: str | None = Field(default=None)
    message: AIMessage | None = Field(default=None)


class Llm(Closeable, BaseModel):
    max_retries: int = Field(default=2)
    max_tokens: int = Field(default=4096)
    name: LLM_NAME = Field(default=LLM_NAME.NEMOTRON_3_5_LIGHTNING)
    provider: LLM_PROVIDER = Field(default=LLM_PROVIDER.OPENROUTER)
    secrets: dict[str, str] = Field(default_factory=dict)
    temperature: float = Field(default=0.0)

    _cost: float | None = PrivateField(default=0.0)
    _http_client: httpx.AsyncClient | None = PrivateField(default=None)
    _input_tokens: int = PrivateField(default=0)
    _llm: BaseChatModel = PrivateField()
    _output_tokens: int = PrivateField(default=0)

    def model_post_init(self, __context: Any) -> None:
        model = LLM_PROVIDER_MODEL.get(self.provider, {}).get(self.name)
        if model is None:
            raise ValueError(f"Model {self.name} is not available for provider {self.provider}")
        self._http_client = httpx.AsyncClient(
            event_hooks={"response": [_log_error_response]},
            timeout=httpx.Timeout(120.0, connect=30.0),
            verify=_ssl_verify(),
        )
        self._llm = ChatOpenAI(
            http_async_client=self._http_client,
            max_completion_tokens=self.max_tokens,
            max_retries=self.max_retries,
            model=model,
            stream_usage=True,
            # None leaves temperature out of the request.
            temperature=None if self.name in LLM_DEFAULT_TEMPERATURE_ONLY else self.temperature,
            **self._provider_kwargs(),
        )

    def _provider_kwargs(self) -> dict[str, Any]:
        match self.provider:
            case LLM_PROVIDER.LMSTUDIO:
                return {
                    "api_key": "lmstudio",
                    "base_url": LLM_PROVIDER_BASE_URL[self.provider],
                    "extra_body": {"chat_template_kwargs": {"enable_thinking": False}},
                }
            case LLM_PROVIDER.OPENROUTER:
                return {"api_key": self._secret(), "base_url": LLM_PROVIDER_BASE_URL[self.provider]}
            case LLM_PROVIDER.LITELLM:
                return {
                    "api_key": self._secret(),
                    "base_url": get_env("LITELLM_PROXY_URL"),
                    # Puts the proxy's cost header in response_metadata.
                    "include_response_headers": True,
                }

    def _secret(self) -> str:
        if self.provider in self.secrets:
            return self.secrets[self.provider]
        env_key = LLM_PROVIDER_SECRET_ENV.get(self.provider)
        return (get_env(env_key) or "") if env_key else ""

    async def aclose(self) -> None:
        if self._http_client is not None:
            await self._http_client.aclose()
            self._http_client = None

    @property
    def llm(self) -> BaseChatModel:
        return self._llm

    @property
    def has_credentials(self) -> bool:
        return self.provider == LLM_PROVIDER.LMSTUDIO or bool(self._secret())

    @property
    def input_tokens(self) -> int:
        return self._input_tokens

    @property
    def output_tokens(self) -> int:
        return self._output_tokens

    @property
    def total_tokens(self) -> int:
        return self._input_tokens + self._output_tokens

    @property
    def cost(self) -> float | None:
        """What the LiteLLM proxy billed (caching included).

        None once any call came back without a price (another provider, or the proxy had none).
        """
        return self._cost

    def reset(self) -> None:
        self._cost = 0.0
        self._input_tokens = 0
        self._output_tokens = 0

    def _record_cost(self, message: BaseMessage) -> None:
        headers = message.response_metadata.get("headers")
        price = headers.get(LITELLM_COST_HEADER) if isinstance(headers, dict) else None
        try:
            cost = None if price is None else float(price)
        except (TypeError, ValueError):
            cost = None
        self._cost = None if cost is None or self._cost is None else self._cost + cost

    def record_usage(self, message: BaseMessage) -> None:
        self._record_cost(message)
        usage = getattr(message, "usage_metadata", None)
        if isinstance(usage, dict):
            input_tokens = usage.get("input_tokens")
            output_tokens = usage.get("output_tokens")
        else:
            metadata = message.response_metadata
            token_usage = metadata.get("token_usage") or metadata.get("usage") or {}
            if not isinstance(token_usage, dict):
                return
            input_tokens = token_usage.get("prompt_tokens") or token_usage.get("input_tokens")
            output_tokens = token_usage.get("completion_tokens") or token_usage.get("output_tokens")
        self._input_tokens += int(input_tokens or 0)
        self._output_tokens += int(output_tokens or 0)

    def bind_tools(
        self,
        tools: list[Tool],
    ) -> None:
        self._llm = cast(BaseChatModel, self.llm.bind_tools(tools))

    def n_tokens(
        self,
        messages: list[AIMessage],
    ) -> int:
        try:
            return self.llm.get_num_tokens_from_messages([x.serialize() for x in messages])
        except (NotImplementedError, KeyError, ValueError):
            text = "".join(
                part
                for message in messages
                for part in [
                    message.text or "",
                    *(c.value for c in message.content or [] if not c.content_type and c.value),
                ]
            )
            return len(tiktoken.get_encoding("cl100k_base").encode(text))

    async def _chunks(
        self,
        messages: list[AIMessage],
    ) -> AsyncIterator[AIMessageChunk]:
        stream = cast(
            AsyncGenerator[AIMessageChunk],
            self.llm.astream([x.serialize() for x in messages]),
        )
        try:
            async with contextlib.aclosing(stream):
                async for chunk in stream:
                    yield chunk
        except Exception as exc:
            logger.error(
                "llm.stream_error model=%s error=%s status=%s body=%s",
                self.name,
                type(exc).__name__,
                getattr(exc, "status_code", None),
                getattr(getattr(exc, "response", None), "text", None),
            )
            raise

    async def stream(
        self,
        messages: list[AIMessage],
    ) -> AsyncIterator[LlmChunk]:
        logger.info("llm.stream model=%s", self.name)
        assembled: AIMessageChunk | None = None
        is_started = False
        async for chunk in self._chunks(messages):
            assembled = chunk if assembled is None else assembled + chunk
            text = _chunk_text(chunk)
            if not is_started:
                text = text.lstrip()
                is_started = bool(text)
            if text:
                yield LlmChunk(delta=text)
        if assembled is not None:
            self.record_usage(assembled)
            yield LlmChunk(message=AIMessage.deserialize(assembled))

    async def stream_prompt(
        self,
        prompt: str,
    ) -> AsyncIterator[LlmChunk]:
        async for chunk in self.stream([AIMessage(role=MessageRole.USER, text=prompt)]):
            yield chunk

    async def run(
        self,
        messages: list[AIMessage],
    ) -> AIMessage:
        logger.info("llm.run model=%s", self.name)
        result = await self.llm.ainvoke([x.serialize() for x in messages])
        self.record_usage(result)
        return AIMessage.deserialize(result)
