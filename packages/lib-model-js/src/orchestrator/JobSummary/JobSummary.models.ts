import { type JOB_STATUS, type JOB_TYPE } from '@lib/model/orchestrator/Job/Job.constants';
import { type ResourceModel } from '@lib/model/resource/Resource/Resource.models';

export type JobSummaryModel = ResourceModel & {
  lastRunAt?: Date;
  lastRunStatus?: JOB_STATUS;
  name: string;
  type: JOB_TYPE;
};
