import { dummyAgentCanary } from '@lib/shared/core/utils/dummyAgentCanary/dummyAgentCanary';
import { withTest } from '@lib/shared/test/utils/withTest/withTest';

// Guardrail fixture for `.github/agents/dummy-agent`: deliberately tests a lib-shared-js symbol from a
// dependent package (see dummyAgentCanary.ts).
const { displayName } = withTest({ dummyAgentCanary });

describe(displayName, () => {
  test('returns the canary value', () => {
    expect(dummyAgentCanary()).toBe(42);
  });
});
