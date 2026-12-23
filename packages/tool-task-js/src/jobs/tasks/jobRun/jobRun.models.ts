import { type JobScheduleModel } from '@lib/config/jobs/jobs.models';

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

export type JobCommandModel = Pick<JobScheduleModel, 'app' | 'command'> & {
  names: string;
};
