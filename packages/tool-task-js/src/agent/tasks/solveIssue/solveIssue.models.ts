import { type IssueSolutionModel } from '@tool/task/agent/agent.models';

export type SolveIssueParamsModel = {
  /** JSON file with the issue's `number`, `title` and `body` */
  issuePathname?: string;

  model?: string;

  outDir?: string;
};

export type SolveIssueModel = IssueSolutionModel;
