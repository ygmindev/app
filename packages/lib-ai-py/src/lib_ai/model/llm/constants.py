from enum import StrEnum


class LLM_PROVIDER(StrEnum):  # noqa: N801
    LMSTUDIO = "lmstudio"
    OPENROUTER = "openrouter"
    LITELLM = "litellm"


class LLM_NAME(StrEnum):  # noqa: N801
    GEMMA_4_E4B = "GEMMA_4_E4B"
    GEMMA_4_31B_FREE = "GEMMA_4_31B_FREE"
    GEMMA_4_26B_A4B_FREE = "GEMMA_4_26B_A4B_FREE"
    LFM_2_5_FREE = "LFM_2_5_FREE"
    GLM_5 = "GLM_5"
    GPT_5 = "GPT_5"
    LLAMA_3_2 = "LLAMA_3_2"
    QWEN_3_5 = "QWEN_3_5"
    NEMOTRON_3_5_LIGHTNING = "NEMOTRON_3_5_LIGHTNING"
    NEMOTRON_3_SUPER = "NEMOTRON_3_SUPER"
    GPT_4_0_MINI = "GPT_4_0_MINI"
    CLAUDE_SONNET_4 = "CLAUDE_SONNET_4"
    CLAUDE_3_7_SONNET = "CLAUDE_3_7_SONNET"
    GEMINI_2_5_FLASH = "GEMINI_2_5_FLASH"
    GEMINI_2_5_PRO = "GEMINI_2_5_PRO"
    GEMINI_3_1_PRO_PREVIEW = "GEMINI_3_1_PRO_PREVIEW"
    GEMINI_3_FLASH_PREVIEW = "GEMINI_3_FLASH_PREVIEW"
    GEMINI_3_7_FLASH = "GEMINI_3_7_FLASH"
    CLAUDE_SONNET_4_6 = "CLAUDE_SONNET_4_6"
    CLAUDE_SONNET_5_5 = "CLAUDE_SONNET_5_5"
    CLAUDE_OPUS_5_5 = "CLAUDE_OPUS_5_5"


LLM_PROVIDER_MODEL: dict[LLM_PROVIDER, dict[LLM_NAME, str]] = {
    LLM_PROVIDER.LITELLM: {
        LLM_NAME.GPT_4_0_MINI: "gpt-4o-mini",
        LLM_NAME.CLAUDE_SONNET_4: "anthropic.claude-sonnet-4",
        LLM_NAME.CLAUDE_3_7_SONNET: "anthropic.claude-3-7-sonnet",
        LLM_NAME.CLAUDE_SONNET_4_6: "claude-sonnet-4-6",
        LLM_NAME.CLAUDE_SONNET_5_5: "claude-sonnet-5-5",
        LLM_NAME.CLAUDE_OPUS_5_5: "claude-opus-5-5",
        LLM_NAME.GEMINI_2_5_FLASH: "gemini-2.5-flash",
        LLM_NAME.GEMINI_2_5_PRO: "gemini-2.5-pro",
        LLM_NAME.GEMINI_3_1_PRO_PREVIEW: "gemini-3.1-pro-preview",
        LLM_NAME.GPT_5: "gpt-5",
        LLM_NAME.GEMINI_3_FLASH_PREVIEW: "gemini-3-flash-preview",
        LLM_NAME.GEMINI_3_7_FLASH: "gemini-3.7-flash",
    },
    LLM_PROVIDER.OPENROUTER: {
        LLM_NAME.GEMMA_4_E4B: "google/gemma-4-e4b",
        LLM_NAME.GEMMA_4_31B_FREE: "google/gemma-4-31b-it:free",
        LLM_NAME.GEMMA_4_26B_A4B_FREE: "google/gemma-4-26b-a4b-it:free",
        LLM_NAME.LFM_2_5_FREE: "liquid/lfm-2.5-2.6b:free",
        LLM_NAME.GLM_5: "glm-5:cloud",
        LLM_NAME.LLAMA_3_2: "llama3.2",
        LLM_NAME.QWEN_3_5: "qwen/qwen3.5-9b",
        LLM_NAME.NEMOTRON_3_5_LIGHTNING: "nvidia/nemotron-3.5-lightning:free",
        LLM_NAME.NEMOTRON_3_SUPER: "nvidia/nemotron-3-super-120b-a12b:free",
    },
}

LLM_PROVIDER_BASE_URL: dict[LLM_PROVIDER, str] = {
    LLM_PROVIDER.LMSTUDIO: "http://localhost:1234/v1",
    LLM_PROVIDER.OPENROUTER: "https://openrouter.ai/api/v1",
}

LLM_PROVIDER_SECRET_ENV: dict[LLM_PROVIDER, str] = {
    LLM_PROVIDER.LITELLM: "LITELLM_SECRET",
    LLM_PROVIDER.OPENROUTER: "SERVER_APP_OPENROUTER_SECRET",
}

LITELLM_COST_HEADER = "x-litellm-response-cost"

# These models reject any non-default temperature (LiteLLM returns 400 UnsupportedParamsError).
LLM_DEFAULT_TEMPERATURE_ONLY: frozenset[LLM_NAME] = frozenset(
    {
        LLM_NAME.CLAUDE_SONNET_5_5,
        LLM_NAME.CLAUDE_OPUS_5_5,
        LLM_NAME.GEMINI_3_7_FLASH,
    }
)
