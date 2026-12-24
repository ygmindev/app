import { type RepositoryModel } from '@lib/backend/database/utils/Database/Database.models';
import { type JobScheduleModel } from '@lib/config/jobs/jobs.models';
import { type JobRunModel as JobRunEntityModel } from '@lib/model/orchestrator/JobRun/JobRun.models';

export type JobRunParamsModel = {
  /** comma-separated job names, takes precedence over `schedule` */
  jobs?: string;

  /** cron that fired */
  schedule?: string;
};

export type JobRunModel = Record<string, never>;

export type SelectJobsParamsModel = {
  jobs: Array<JobScheduleModel>;

  /** comma-separated job names, takes precedence over `schedule` */
  names?: string;

  /** cron that fired */
  schedule?: string;
};

export type SelectJobsModel = Array<JobScheduleModel>;

export type GetRunMetaModel = {
  runUrl?: string;

  trigger: string;
};

export type RunTrackedParamsModel = {
  command: string;

  name: string;

  /** undefined when the database could not be opened */
  repository?: RepositoryModel<JobRunEntityModel>;

  root: string;
};
