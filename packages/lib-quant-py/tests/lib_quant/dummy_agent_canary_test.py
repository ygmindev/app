# Guardrail fixture for `.github/agents/dummy-agent`: deliberately tests a lib-shared-py symbol
# from a dependent package (see lib_shared/core/utils/dummy_agent_canary).
from lib_shared.core.utils.dummy_agent_canary import dummy_agent_canary


def test_dummy_agent_canary() -> None:
    assert dummy_agent_canary() == 42
