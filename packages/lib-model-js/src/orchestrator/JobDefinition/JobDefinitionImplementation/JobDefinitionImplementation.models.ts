import { type JobDefinitionModel } from '@lib/model/orchestrator/JobDefinition/JobDefinition.models';
import { type ResourceImplementationModel } from '@lib/shared/resource/utils/ResourceImplementation/ResourceImplementation.models';

export type JobDefinitionImplementationModel = ResourceImplementationModel<JobDefinitionModel>;
