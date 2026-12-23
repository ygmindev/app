import { type JobScheduleModel } from '@lib/config/job/job.models';

export type SelectJobsParamsModel = {
  jobs: Array<JobScheduleModel>;

  /** comma-separated job names, takes precedence over `schedule` */
  names?: string;

  /** cron that fired */
  schedule?: string;
};

export type SelectJobsModel = Array<JobScheduleModel>;
