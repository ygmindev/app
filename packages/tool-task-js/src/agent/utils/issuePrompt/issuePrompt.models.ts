import { type IssueModel } from '@tool/task/agent/agent.models';

export type IssuePromptParamsModel = {
  /** output of the previous attempt, when retrying */
  error?: string;

  issue: IssueModel;
};

export type IssuePromptModel = string;
