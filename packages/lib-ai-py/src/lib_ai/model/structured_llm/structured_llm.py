import json
from collections.abc import Sequence
from typing import Any, Literal, cast

from langchain_core.messages import BaseMessage
from lib_shared.core.utils.base_model.base_model import BaseModel
from lib_shared.core.utils.field.field import Field
from lib_shared.core.utils.logger.logger import logger
from pydantic import ValidationError

from lib_ai.agent.utils.ai_message.ai_message import AIMessage
from lib_ai.agent.utils.closeable.closeable import Closeable
from lib_ai.model.llm.llm import Llm
from lib_ai.model.structured_llm.decode_schema_strings import decode_schema_strings
from lib_ai.model.structured_llm.strict_json_schema import strict_json_schema

type StructuredMethod = Literal["function_calling", "json_schema"]


def _content_text(raw: Any) -> str | None:
    content = getattr(raw, "content", None)
    if isinstance(content, str):
        return content.strip() or None
    if not isinstance(content, list):
        return None
    texts = [block.get("text") if isinstance(block, dict) else block for block in content]
    parts = [text.strip() for text in texts if isinstance(text, str) and text.strip()]
    return "\n".join(parts) or None


def _tool_arguments(raw: Any) -> list[dict[str, Any]]:
    """Every tool-call argument dict found on a raw response, in provider order."""
    arguments: list[Any] = [
        call.get("args")
        for call in getattr(raw, "tool_calls", None) or []
        if isinstance(call, dict)
    ]
    additional = getattr(raw, "additional_kwargs", None) or {}
    arguments.append(additional.get("parsed"))
    for call in additional.get("tool_calls") or []:
        value = (call.get("function") or {}).get("arguments") if isinstance(call, dict) else None
        if isinstance(value, str) and value.strip():
            try:
                value = json.loads(value)
            except json.JSONDecodeError:
                continue
        arguments.append(value)
    return [value for value in arguments if isinstance(value, dict)]


class StructuredLlm(Closeable, BaseModel):
    llm: Llm = Field(default_factory=Llm)
    method: StructuredMethod | None = Field(default=None)
    output_schema: type[BaseModel] | None = Field(default=None)
    strict_schema: bool = Field(default=False)

    @property
    def structured_method(self) -> StructuredMethod:
        if self.method is not None:
            return self.method
        return "json_schema" if self.llm.name.startswith("CLAUDE") else "function_calling"

    @property
    def input_tokens(self) -> int:
        return self.llm.input_tokens

    @property
    def output_tokens(self) -> int:
        return self.llm.output_tokens

    @property
    def total_tokens(self) -> int:
        return self.llm.total_tokens

    @property
    def cost(self) -> float | None:
        return self.llm.cost

    def reset(self) -> None:
        self.llm.reset()

    async def aclose(self) -> None:
        await self.llm.aclose()

    @staticmethod
    def _coerce[TSchema: BaseModel](
        result: Any,
        schema: type[TSchema],
    ) -> TSchema:
        if isinstance(result, schema):
            return result
        if isinstance(result, BaseModel):
            result = result.model_dump(by_alias=True)
        if isinstance(result, dict):
            return schema.model_validate(decode_schema_strings(result, schema))
        raise TypeError(
            f"Expected structured output of type {schema.__name__}, got {type(result).__name__}"
        )

    def _recover[TSchema: BaseModel](
        self,
        raw: Any,
        schema: type[TSchema],
    ) -> TSchema | None:
        """Salvage a valid result from tool-call arguments or (fenced) JSON content."""
        candidates: list[Any] = _tool_arguments(raw)
        if content := _content_text(raw):
            text = content.removeprefix("```json").removeprefix("```").removesuffix("```")
            try:
                candidates.append(json.loads(text))
            except json.JSONDecodeError:
                pass
        for candidate in candidates:
            if not isinstance(candidate, dict):
                continue
            try:
                return self._coerce(candidate, schema)
            except ValidationError:
                continue
        return None

    async def run[TSchema: BaseModel](
        self,
        messages: Sequence[AIMessage | BaseMessage],
        schema: type[TSchema] | None = None,
    ) -> TSchema:
        """
        `AIMessage` is a database document, so it only works once a `Database` is open.
        Pass LangChain messages to run without one.
        """
        schema = schema or cast(type[TSchema] | None, self.output_schema)
        if schema is None:
            raise ValueError("output_schema is required")
        method = self.structured_method
        logger.info(
            "structured_llm.run model=%s schema=%s method=%s max_tokens=%s",
            self.llm.name,
            schema.__name__,
            method,
            self.llm.max_tokens,
        )
        structured = self.llm.llm.with_structured_output(
            strict_json_schema(schema)
            if self.strict_schema and method == "json_schema"
            else schema,
            include_raw=True,
            method=method,
        )
        result = await structured.ainvoke(
            [m if isinstance(m, BaseMessage) else m.serialize() for m in messages]
        )
        if not isinstance(result, dict):
            return self._coerce(result, schema)

        raw = result.get("raw")
        if raw is not None:
            self.llm.record_usage(raw)

        if (parsed := result.get("parsed")) is not None:
            try:
                return self._coerce(parsed, schema)
            except ValidationError:
                pass

        if (recovered := self._recover(raw, schema)) is not None:
            logger.warn(
                "structured output recovered model=%s schema=%s", self.llm.name, schema.__name__
            )
            return recovered

        parsing_error = result.get("parsing_error")
        detail = (
            f"{type(parsing_error).__name__}: {parsing_error}"
            if parsing_error
            else "parsed is None"
        )
        metadata = getattr(raw, "response_metadata", None) or {}
        finish_reason = metadata.get("finish_reason") or metadata.get("finishReason")
        logger.error(
            "structured output parsing failed model=%s schema=%s detail=%s finish_reason=%r",
            self.llm.name,
            schema.__name__,
            detail,
            finish_reason,
        )
        if finish_reason == "length":
            raise ValueError(
                "structured output truncated "
                f"(finish_reason=length, max_tokens={self.llm.max_tokens})"
            )
        raise ValueError(f"structured output parsing failed ({detail})")
