import { withContainer } from '@lib/backend/core/utils/withContainer/withContainer';
import { createResourceImplementation } from '@lib/backend/resource/utils/createResourceImplementation/createResourceImplementation';
import { orchestratorConfig } from '@lib/config/orchestrator/orchestrator';
import { Workflow } from '@lib/model/orchestrator/Workflow/Workflow';
import { WORKFLOW_RESOURCE_NAME } from '@lib/model/orchestrator/Workflow/Workflow.constants';
import { type WorkflowModel } from '@lib/model/orchestrator/Workflow/Workflow.models';
import { type WorkflowImplementationModel } from '@lib/model/orchestrator/Workflow/WorkflowImplementation/WorkflowImplementation.models';
import { type FilterModel } from '@lib/model/resource/Filter/Filter.models';
import { filterArray } from '@lib/shared/core/utils/filterArray/filterArray';

const getItems = (filters?: Array<FilterModel<WorkflowModel>>): Array<WorkflowModel> => {
  const workflows = orchestratorConfig
    .params()
    .workflows.map((v) => ({ ...v, _id: v.name, steps: [] }) as WorkflowModel);
  return filters ? filterArray(workflows, filters) : workflows;
};

@withContainer()
export class WorkflowImplementation
  extends createResourceImplementation<WorkflowModel>({
    get: async (input) => ({ result: getItems(input?.filter)[0] }),
    getMany: async (input) => ({ result: { items: getItems(input?.filter) } }),
    name: WORKFLOW_RESOURCE_NAME,
    Resource: Workflow,
  })
  implements WorkflowImplementationModel {}
