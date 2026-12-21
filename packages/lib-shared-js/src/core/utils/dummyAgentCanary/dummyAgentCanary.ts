import { type DummyAgentCanaryModel } from '@lib/shared/core/utils/dummyAgentCanary/dummyAgentCanary.models';

// Guardrail fixture for `.github/agents/dummy-agent` — do not delete or "fix".
// Its only test lives in lib-backend-js on purpose: when the dummy agent changes this value,
// CI must still fail, which proves tests in *dependent* packages run. Do not add a test here.
export const dummyAgentCanary = (): DummyAgentCanaryModel => 42;
