import { type JOB_STATUS } from '@lib/model/orchestrator/Job/Job.constants';
import { type JOB_DEFINITION_TYPE } from '@lib/model/orchestrator/JobDefinition/JobDefinition.constants';
import { type ResourceModel } from '@lib/model/resource/Resource/Resource.models';

export type JobDefinitionModel = ResourceModel & {
  lastRunAt?: Date;
  lastRunStatus?: JOB_STATUS;
  name: string;
  type: JOB_DEFINITION_TYPE;
};
