import { type IssueModel, type IssueSolutionModel } from '@tool/task/agent/agent.models';

export type SolutionPullRequestParamsModel = {
  issue: IssueModel;

  solution: IssueSolutionModel;
};

export type SolutionPullRequestModel = {
  body: string;

  isDraft: boolean;

  title: string;
};
