import { type JOB_STATUS } from '@lib/model/orchestrator/Job/Job.constants';

export type UpdateJobStatusParamsModel = {
  error?: string;
  id: string;
  status: JOB_STATUS;
};

export type UpdateJobStatusModel = void;
