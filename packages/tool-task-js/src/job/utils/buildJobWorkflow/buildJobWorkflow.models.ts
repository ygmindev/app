import { type JobConfigModel } from '@lib/config/job/job.models';

export type BuildJobWorkflowParamsModel = Pick<JobConfigModel, 'jobs' | 'timezone'>;

export type BuildJobWorkflowModel = string;
