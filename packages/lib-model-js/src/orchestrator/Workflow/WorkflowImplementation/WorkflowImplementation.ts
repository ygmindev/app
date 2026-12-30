import { withContainer } from '@lib/backend/core/utils/withContainer/withContainer';
import { createResourceImplementation } from '@lib/backend/resource/utils/createResourceImplementation/createResourceImplementation';
import { orchestratorConfig } from '@lib/config/orchestrator/orchestrator';
import { JOB_TYPE } from '@lib/model/orchestrator/Job/Job.constants';
import { JobImplementation } from '@lib/model/orchestrator/Job/JobImplementation/JobImplementation';
import { Workflow } from '@lib/model/orchestrator/Workflow/Workflow';
import { WORKFLOW_RESOURCE_NAME } from '@lib/model/orchestrator/Workflow/Workflow.constants';
import { type WorkflowModel } from '@lib/model/orchestrator/Workflow/Workflow.models';
import { type WorkflowImplementationModel } from '@lib/model/orchestrator/Workflow/WorkflowImplementation/WorkflowImplementation.models';
import { type FilterModel } from '@lib/model/resource/Filter/Filter.models';
import { Container } from '@lib/shared/core/utils/Container/Container';
import { filterArray } from '@lib/shared/core/utils/filterArray/filterArray';

const getItems = (filters?: Array<FilterModel<WorkflowModel>>): Array<WorkflowModel> => {
  const workflows = orchestratorConfig
    .params()
    .workflows.map((v) => ({ ...v, _id: v.name, steps: [] }) as WorkflowModel);
  return filters ? filterArray(workflows, filters) : workflows;
};

const withLastRun = async (workflow: WorkflowModel): Promise<WorkflowModel> => {
  const { result } = await Container.get(JobImplementation).getMany({
    filter: [
      { field: 'type', value: JOB_TYPE.WORKFLOW },
      { field: 'name', value: workflow.name },
    ],
    options: { limit: 1, sortBy: [{ key: 'created', order: false }] },
  });
  const [job] = result?.items ?? [];
  return job ? { ...workflow, lastRunAt: job.created, lastRunStatus: job.status } : workflow;
};

@withContainer()
export class WorkflowImplementation
  extends createResourceImplementation<WorkflowModel>({
    get: async (input) => {
      const [workflow] = getItems(input?.filter);
      return { result: workflow && (await withLastRun(workflow)) };
    },
    getMany: async (input) => ({
      result: { items: await Promise.all(getItems(input?.filter).map(withLastRun)) },
    }),
    name: WORKFLOW_RESOURCE_NAME,
    Resource: Workflow,
  })
  implements WorkflowImplementationModel {}
