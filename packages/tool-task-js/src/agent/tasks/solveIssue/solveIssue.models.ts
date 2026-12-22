import { type IssueSolutionModel } from '@tool/task/agent/agent.models';

export type SolveIssueParamsModel = {
  issuePathname?: string;

  model?: string;

  outDir?: string;
};

export type SolveIssueModel = IssueSolutionModel;
