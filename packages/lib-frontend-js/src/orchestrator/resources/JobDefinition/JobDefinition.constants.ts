import { type ResourceParamsModel } from '@lib/frontend/resource/resource.models';
import { JOB_DEFINITION_RESOURCE_NAME } from '@lib/model/orchestrator/JobDefinition/JobDefinition.constants';
import { type JobDefinitionModel } from '@lib/model/orchestrator/JobDefinition/JobDefinition.models';

export const JOB_DEFINITION_RESOURCE_PARAMS = {
  fields: [{ id: 'lastRunAt' }, { id: 'lastRunStatus' }, { id: 'name' }, { id: 'type' }],
  name: JOB_DEFINITION_RESOURCE_NAME,
} satisfies ResourceParamsModel<JobDefinitionModel>;
