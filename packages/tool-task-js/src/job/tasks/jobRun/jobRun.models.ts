import { type AppTaskParamsModel } from '@tool/task/core/core.models';

export type JobRunParamsModel = AppTaskParamsModel & {
  /** comma-separated job names */
  jobs: string;
};

export type JobRunModel = Record<string, never>;
