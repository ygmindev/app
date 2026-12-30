import { withContainer } from '@lib/backend/core/utils/withContainer/withContainer';
import { createResourceImplementation } from '@lib/backend/resource/utils/createResourceImplementation/createResourceImplementation';
import { orchestratorConfig } from '@lib/config/orchestrator/orchestrator';
import { Pipeline } from '@lib/model/orchestrator/Pipeline/Pipeline';
import { PIPELINE_RESOURCE_NAME } from '@lib/model/orchestrator/Pipeline/Pipeline.constants';
import { type PipelineModel } from '@lib/model/orchestrator/Pipeline/Pipeline.models';
import { type PipelineImplementationModel } from '@lib/model/orchestrator/Pipeline/PipelineImplementation/PipelineImplementation.models';
import { type WorkflowModel } from '@lib/model/orchestrator/Workflow/Workflow.models';
import { NotFoundError } from '@lib/shared/core/errors/NotFoundError/NotFoundError';

const getItems = (): Array<PipelineModel> => {
  const { pipelines, workflows } = orchestratorConfig.params();
  return pipelines.map(({ name, workflows: workflowNames }) => ({
    _id: name,
    name,
    workflows: workflowNames.map((workflowName) => {
      const workflow = workflows.find((v) => v.name === workflowName);
      if (!workflow) throw new NotFoundError(workflowName);
      return { ...workflow, _id: workflow.name, steps: [] } as WorkflowModel;
    }),
  }));
};

@withContainer()
export class PipelineImplementation
  extends createResourceImplementation<PipelineModel>({
    getMany: async () => ({ result: { items: getItems() } }),
    name: PIPELINE_RESOURCE_NAME,
    Resource: Pipeline,
  })
  implements PipelineImplementationModel {}
