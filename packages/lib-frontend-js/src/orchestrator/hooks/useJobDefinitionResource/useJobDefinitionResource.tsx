import { type UseJobDefinitionResourceModel } from '@lib/frontend/orchestrator/hooks/useJobDefinitionResource/useJobDefinitionResource.models';
import { JOB_DEFINITION_RESOURCE_PARAMS } from '@lib/frontend/orchestrator/resources/JobDefinition/JobDefinition.constants';
import { useResource } from '@lib/frontend/resource/hooks/useResource/useResource';
import { type JobDefinitionModel } from '@lib/model/orchestrator/JobDefinition/JobDefinition.models';

export const useJobDefinitionResource = (): UseJobDefinitionResourceModel =>
  useResource<JobDefinitionModel>({
    ...JOB_DEFINITION_RESOURCE_PARAMS,
  });
