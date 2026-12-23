import { type JobConfigModel } from '@lib/config/job/job.models';

export type SyncScheduleParamsModel = Pick<JobConfigModel, 'jobs' | 'timezone'> & {
  /** workflow file content */
  content: string;
};

export type SyncScheduleModel = string;
