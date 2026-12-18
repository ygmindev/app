import asyncio
from typing import Any, cast

import pytest
from langchain_core.messages import AIMessage as LangchainAIMessage
from lib_shared.core.utils.base_model.base_model import BaseModel
from lib_shared.core.utils.field.field import Field

from lib_ai.model.llm.constants import LLM_NAME, LLM_PROVIDER
from lib_ai.model.llm.llm import Llm
from lib_ai.model.structured_llm.constants import JSON_TEXT_HINT
from lib_ai.model.structured_llm.structured_llm import (
    StructuredLlm,
    decode_schema_strings,
    strict_json_schema,
)


class _Item(BaseModel):
    label: str
    score: int = Field(default=0)


class _Result(BaseModel):
    items: list[_Item] = Field(default_factory=list)
    extra: dict[str, Any] = Field(default_factory=dict)
    note: str = Field(default="")


class _FakeStructured:
    def __init__(self, result: dict[str, Any]) -> None:
        self._result = result

    async def ainvoke(self, messages: list[Any]) -> dict[str, Any]:
        return self._result


class _FakeChatModel:
    def __init__(self, result: dict[str, Any]) -> None:
        self.result = result
        self.calls: list[dict[str, Any]] = []

    def with_structured_output(self, schema: Any, **kwargs: Any) -> _FakeStructured:
        self.calls.append({"schema": schema, **kwargs})
        return _FakeStructured(self.result)


def _structured(result: dict[str, Any], **kwargs: Any) -> tuple[StructuredLlm, _FakeChatModel]:
    llm = Llm(
        provider=LLM_PROVIDER.LITELLM,
        name=LLM_NAME.GPT_5,
        secrets={LLM_PROVIDER.LITELLM: "test"},
    )
    fake = _FakeChatModel(result)
    llm._llm = cast(Any, fake)
    return StructuredLlm(llm=llm, **kwargs), fake


def _raw(**kwargs: Any) -> LangchainAIMessage:
    return LangchainAIMessage(
        content=kwargs.pop("content", ""),
        usage_metadata={"input_tokens": 3, "output_tokens": 4, "total_tokens": 7},
        **kwargs,
    )


def test_strict_json_schema_closes_objects_and_drops_defaults() -> None:
    schema = strict_json_schema(_Result)
    assert schema["additionalProperties"] is False
    assert "default" not in schema["properties"]["note"]
    assert schema["properties"]["extra"]["type"] == "string"
    assert schema["properties"]["extra"]["description"] == JSON_TEXT_HINT
    assert schema["$defs"]["_Item"]["additionalProperties"] is False
    assert schema["title"] == "Result"


def test_decode_schema_strings_only_decodes_where_schema_expects_containers() -> None:
    value = {"items": '[{"label": "a", "score": 1}]', "note": '{"keep": "as text"}'}
    decoded = decode_schema_strings(value, _Result)
    assert decoded["items"] == [{"label": "a", "score": 1}]
    assert decoded["note"] == '{"keep": "as text"}'


def test_run_returns_parsed_output_and_records_usage() -> None:
    structured, fake = _structured(
        {"raw": _raw(), "parsed": {"items": '[{"label": "a"}]'}, "parsing_error": None}
    )
    result = asyncio.run(structured.run([], _Result))
    assert result.items == [_Item(label="a")]
    assert structured.total_tokens == 7
    assert fake.calls[0]["method"] == "function_calling"


def test_run_recovers_from_raw_tool_call_arguments() -> None:
    raw = _raw(tool_calls=[{"name": "_Result", "args": {"note": "recovered"}, "id": "1"}])
    structured, _ = _structured({"raw": raw, "parsed": None, "parsing_error": None})
    assert asyncio.run(structured.run([], _Result)).note == "recovered"


def test_run_recovers_from_fenced_json_content() -> None:
    raw = _raw(content='```json\n{"note": "from text"}\n```')
    structured, _ = _structured({"raw": raw, "parsed": None, "parsing_error": None})
    assert asyncio.run(structured.run([], _Result)).note == "from text"


def test_run_reports_truncated_output() -> None:
    raw = _raw(content="{", response_metadata={"finish_reason": "length"})
    structured, _ = _structured({"raw": raw, "parsed": None, "parsing_error": None})
    with pytest.raises(ValueError, match="truncated"):
        asyncio.run(structured.run([], _Result))


def test_strict_schema_with_json_schema_method_sends_strict_schema() -> None:
    structured, fake = _structured(
        {"raw": _raw(), "parsed": {"note": "ok"}, "parsing_error": None},
        method="json_schema",
        strict_schema=True,
    )
    asyncio.run(structured.run([], _Result))
    assert isinstance(fake.calls[0]["schema"], dict)
    assert fake.calls[0]["schema"]["additionalProperties"] is False
