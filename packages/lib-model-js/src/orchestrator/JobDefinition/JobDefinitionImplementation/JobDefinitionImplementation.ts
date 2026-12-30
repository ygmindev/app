import { withContainer } from '@lib/backend/core/utils/withContainer/withContainer';
import { createResourceImplementation } from '@lib/backend/resource/utils/createResourceImplementation/createResourceImplementation';
import { orchestratorConfig } from '@lib/config/orchestrator/orchestrator';
import { type JOB_STATUS } from '@lib/model/orchestrator/Job/Job.constants';
import { JobImplementation } from '@lib/model/orchestrator/Job/JobImplementation/JobImplementation';
import { JobDefinition } from '@lib/model/orchestrator/JobDefinition/JobDefinition';
import {
  JOB_DEFINITION_RESOURCE_NAME,
  JOB_DEFINITION_TYPE,
} from '@lib/model/orchestrator/JobDefinition/JobDefinition.constants';
import { type JobDefinitionModel } from '@lib/model/orchestrator/JobDefinition/JobDefinition.models';
import { type JobDefinitionImplementationModel } from '@lib/model/orchestrator/JobDefinition/JobDefinitionImplementation/JobDefinitionImplementation.models';
import { Container } from '@lib/shared/core/utils/Container/Container';

type LatestRunModel = {
  lastRunAt?: Date;
  lastRunStatus?: JOB_STATUS;
};

const getLatestRun = async (workflowName: string): Promise<LatestRunModel | undefined> => {
  const { result } = await Container.get(JobImplementation).getMany({
    filter: [{ field: 'workflowName', value: workflowName }],
    options: { limit: 1, sortBy: [{ key: 'created', order: false }] },
  });
  const [job] = result?.items ?? [];
  return job ? { lastRunAt: job.created, lastRunStatus: job.status } : undefined;
};

const getLatestRuns = async (
  workflowNames: Array<string>,
): Promise<Record<string, LatestRunModel>> => {
  const runs = await Promise.all(
    workflowNames.map(async (name) => [name, await getLatestRun(name)] as const),
  );
  return Object.fromEntries(runs.flatMap(([name, run]) => (run ? [[name, run] as const] : [])));
};

const getItems = async (): Promise<Array<JobDefinitionModel>> => {
  const { pipelines, tasks, workflows } = orchestratorConfig.params();
  const latest = await getLatestRuns(workflows.map(({ name }) => name));

  const pipelineItems: Array<JobDefinitionModel> = pipelines.map(({ name, workflows }) => {
    const [run] = workflows
      .map((workflowName) => latest[workflowName])
      .filter((r): r is LatestRunModel => !!r?.lastRunAt)
      .sort((a, b) => new Date(b.lastRunAt!).getTime() - new Date(a.lastRunAt!).getTime());
    return {
      _id: `${JOB_DEFINITION_TYPE.PIPELINE}:${name}`,
      lastRunAt: run?.lastRunAt,
      lastRunStatus: run?.lastRunStatus,
      name,
      type: JOB_DEFINITION_TYPE.PIPELINE,
    };
  });

  const workflowItems: Array<JobDefinitionModel> = workflows.map(({ name }) => ({
    _id: `${JOB_DEFINITION_TYPE.WORKFLOW}:${name}`,
    lastRunAt: latest[name]?.lastRunAt,
    lastRunStatus: latest[name]?.lastRunStatus,
    name,
    type: JOB_DEFINITION_TYPE.WORKFLOW,
  }));

  const taskItems: Array<JobDefinitionModel> = Object.keys(tasks ?? {}).map((name) => ({
    _id: `${JOB_DEFINITION_TYPE.TASK}:${name}`,
    lastRunAt: latest[name]?.lastRunAt,
    lastRunStatus: latest[name]?.lastRunStatus,
    name,
    type: JOB_DEFINITION_TYPE.TASK,
  }));

  return [...pipelineItems, ...workflowItems, ...taskItems];
};

@withContainer()
export class JobDefinitionImplementation
  extends createResourceImplementation<JobDefinitionModel>({
    getMany: async () => ({ result: { items: await getItems() } }),
    name: JOB_DEFINITION_RESOURCE_NAME,
    Resource: JobDefinition,
  })
  implements JobDefinitionImplementationModel {}
