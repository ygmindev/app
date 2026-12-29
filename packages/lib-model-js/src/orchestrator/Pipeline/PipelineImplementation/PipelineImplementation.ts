import { withContainer } from '@lib/backend/core/utils/withContainer/withContainer';
import { createResourceImplementation } from '@lib/backend/resource/utils/createResourceImplementation/createResourceImplementation';
import { orchestratorConfig } from '@lib/config/orchestrator/orchestrator';
import { Pipeline } from '@lib/model/orchestrator/Pipeline/Pipeline';
import { PIPELINE_RESOURCE_NAME } from '@lib/model/orchestrator/Pipeline/Pipeline.constants';
import { type PipelineModel } from '@lib/model/orchestrator/Pipeline/Pipeline.models';
import { type PipelineImplementationModel } from '@lib/model/orchestrator/Pipeline/PipelineImplementation/PipelineImplementation.models';
import { type WorkflowModel } from '@lib/model/orchestrator/Workflow/Workflow.models';

const getItems = (): Array<PipelineModel> =>
  orchestratorConfig.params().pipelines.map(({ name, workflows }) => ({
    _id: name,
    name,
    workflows: workflows.map((v) => ({ ...v, _id: v.name, steps: [] }) as WorkflowModel),
  }));

@withContainer()
export class PipelineImplementation
  extends createResourceImplementation<PipelineModel>({
    getMany: async () => ({ result: { items: getItems() } }),
    name: PIPELINE_RESOURCE_NAME,
    Resource: Pipeline,
  })
  implements PipelineImplementationModel {}
