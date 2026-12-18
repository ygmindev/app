from typing import cast

from langchain_core.messages import AIMessageChunk
from langchain_openai import ChatOpenAI

from lib_ai.model.llm.constants import LLM_NAME, LLM_PROVIDER
from lib_ai.model.llm.llm import Llm
from lib_ai.model.llm_chargeable.llm_chargeable import LlmChargeable


def _litellm(name: LLM_NAME = LLM_NAME.GPT_5) -> Llm:
    return Llm(provider=LLM_PROVIDER.LITELLM, name=name, secrets={LLM_PROVIDER.LITELLM: "test"})


def _chunk(
    cost: str | None = None,
    input_tokens: int = 10,
    output_tokens: int = 5,
) -> AIMessageChunk:
    headers = {} if cost is None else {"x-litellm-response-cost": cost}
    return AIMessageChunk(
        content="",
        usage_metadata={
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "total_tokens": input_tokens + output_tokens,
        },
        response_metadata={"headers": headers},
    )


def _temperature(name: LLM_NAME) -> float | None:
    return cast(ChatOpenAI, _litellm(name).llm).temperature


def test_temperature_is_omitted_for_default_temperature_only_models() -> None:
    assert _temperature(LLM_NAME.CLAUDE_OPUS_5_5) is None
    assert _temperature(LLM_NAME.GPT_4_0_MINI) == 0.0


def test_records_tokens_and_billed_cost() -> None:
    llm = _litellm()
    llm.record_usage(_chunk(cost="0.25"))
    llm.record_usage(_chunk(cost="0.5", input_tokens=1, output_tokens=2))
    assert llm.input_tokens == 11
    assert llm.output_tokens == 7
    assert llm.total_tokens == 18
    assert llm.cost == 0.75


def test_cost_is_none_once_a_call_has_no_price() -> None:
    llm = _litellm()
    llm.record_usage(_chunk(cost="0.25"))
    llm.record_usage(_chunk(cost=None))
    llm.record_usage(_chunk(cost="0.25"))
    assert llm.cost is None


def test_reset_clears_usage_and_cost() -> None:
    llm = _litellm()
    llm.record_usage(_chunk(cost=None))
    llm.reset()
    assert (llm.input_tokens, llm.output_tokens, llm.cost) == (0, 0, 0.0)


def test_llm_chargeable_reports_wrapped_llm_usage() -> None:
    llm = _litellm()
    llm.record_usage(_chunk(cost="0.1"))
    chargeable = LlmChargeable(llm=llm)
    assert chargeable.total_tokens == 15
    assert chargeable.cost == 0.1
    assert LlmChargeable().cost == 0.0
