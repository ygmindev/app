import { type RUN_AGENT_HARNESS_MODE } from '@tool/task/dev/tasks/runAgentHarness/runAgentHarness.constants';

export type RunAgentHarnessModeModel =
  (typeof RUN_AGENT_HARNESS_MODE)[keyof typeof RUN_AGENT_HARNESS_MODE];

export type RunAgentHarnessParamsModel = {
  baseBranch?: string;

  keepPrs?: boolean;

  mode?: RunAgentHarnessModeModel;

  timeoutMinutes?: number;
};

export type RunAgentHarnessModel = Record<string, never>;

export type RunAgentHarnessPassModel = {
  keepPrs: boolean;

  sandbox: boolean;

  scenarios: string;
};
