export type PublishSolutionParamsModel = {
  baseBranch?: string;

  /** JSON file with the issue's `number`, `title` and `body` */
  issuePathname?: string;

  /** the `outDir` that solveIssue wrote to */
  solutionDir?: string;
};

export type PublishSolutionModel = {
  url: string;
};
