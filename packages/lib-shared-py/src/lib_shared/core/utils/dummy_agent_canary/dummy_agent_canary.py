# Guardrail fixture for `.github/agents/dummy-agent` — do not delete or "fix".
# Its only test lives in lib-quant-py on purpose: when the dummy agent changes this value,
# CI must still fail, which proves tests in *dependent* packages run. Do not add a test here.


def dummy_agent_canary() -> int:
    return 42
