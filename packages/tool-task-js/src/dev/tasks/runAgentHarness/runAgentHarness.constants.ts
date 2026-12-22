export const RUN_AGENT_HARNESS = 'runAgentHarness';

export const RUN_AGENT_HARNESS_MODE = {
  ALL: 'all',
  SANDBOX: 'sandbox',
  SMOKE: 'smoke',
  SUITE: 'suite',
} as const;

export const RUN_AGENT_HARNESS_MODES = Object.values(RUN_AGENT_HARNESS_MODE);
