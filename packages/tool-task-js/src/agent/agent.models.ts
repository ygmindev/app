export type IssueModel = {
  body?: string | null;

  number: number;

  title: string;
};

export type IssueSolutionModel = {
  /** output of the last failed attempt, when `isSuccess` is false */
  error?: string;

  isSuccess: boolean;

  model: string;
};
