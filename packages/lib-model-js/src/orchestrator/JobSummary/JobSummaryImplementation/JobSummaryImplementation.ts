import { withContainer } from '@lib/backend/core/utils/withContainer/withContainer';
import { createResourceImplementation } from '@lib/backend/resource/utils/createResourceImplementation/createResourceImplementation';
import { orchestratorConfig } from '@lib/config/orchestrator/orchestrator';
import { type JOB_STATUS, JOB_TYPE } from '@lib/model/orchestrator/Job/Job.constants';
import { JobImplementation } from '@lib/model/orchestrator/Job/JobImplementation/JobImplementation';
import { JobSummary } from '@lib/model/orchestrator/JobSummary/JobSummary';
import { JOB_SUMMARY_RESOURCE_NAME } from '@lib/model/orchestrator/JobSummary/JobSummary.constants';
import { type JobSummaryModel } from '@lib/model/orchestrator/JobSummary/JobSummary.models';
import { type JobSummaryImplementationModel } from '@lib/model/orchestrator/JobSummary/JobSummaryImplementation/JobSummaryImplementation.models';
import { Container } from '@lib/shared/core/utils/Container/Container';

type LatestRunModel = {
  lastRunAt?: Date;
  lastRunStatus?: JOB_STATUS;
};

const getLatestRun = async (type: JOB_TYPE, name: string): Promise<LatestRunModel | undefined> => {
  const { result } = await Container.get(JobImplementation).getMany({
    filter: [
      { field: 'type', value: type },
      { field: 'name', value: name },
    ],
    options: { limit: 1, sortBy: [{ key: 'created', order: false }] },
  });
  const [job] = result?.items ?? [];
  return job ? { lastRunAt: job.created, lastRunStatus: job.status } : undefined;
};

const getItems = async (): Promise<Array<JobSummaryModel>> => {
  const { pipelines, tasks, workflows } = orchestratorConfig.params();
  const entries: Array<{ name: string; type: JOB_TYPE }> = [
    ...pipelines.map(({ name }) => ({ name, type: JOB_TYPE.PIPELINE })),
    ...workflows.map(({ name }) => ({ name, type: JOB_TYPE.WORKFLOW })),
    ...Object.keys(tasks ?? {}).map((name) => ({ name, type: JOB_TYPE.TASK })),
  ];

  return Promise.all(
    entries.map(async ({ name, type }) => {
      const run = await getLatestRun(type, name);
      return {
        _id: `${type}:${name}`,
        lastRunAt: run?.lastRunAt,
        lastRunStatus: run?.lastRunStatus,
        name,
        type,
      };
    }),
  );
};

@withContainer()
export class JobSummaryImplementation
  extends createResourceImplementation<JobSummaryModel>({
    getMany: async () => ({ result: { items: await getItems() } }),
    name: JOB_SUMMARY_RESOURCE_NAME,
    Resource: JobSummary,
  })
  implements JobSummaryImplementationModel {}
