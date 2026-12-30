import { withContainer } from '@lib/backend/core/utils/withContainer/withContainer';
import { statusUpdate } from '@lib/backend/orchestrator/tasks/statusUpdate/statusUpdate.task';
import { getClient } from '@lib/backend/orchestrator/utils/getClient/getClient';
import { createEntityResourceImplementation } from '@lib/backend/resource/utils/createEntityResourceImplementation/createEntityResourceImplementation';
import { orchestratorConfig } from '@lib/config/orchestrator/orchestrator';
import {
  JOB_RESOURCE_NAME,
  JOB_STATUS,
  JOB_STATUS_FINISHED,
} from '@lib/model/orchestrator/Job/Job.constants';
import { Job } from '@lib/model/orchestrator/Job/Job.entity';
import { type JobModel } from '@lib/model/orchestrator/Job/Job.models';
import { type JobImplementationModel } from '@lib/model/orchestrator/Job/JobImplementation/JobImplementation.models';
import { InvalidArgumentError } from '@lib/shared/core/errors/InvalidArgumentError/InvalidArgumentError';
import { NotFoundError } from '@lib/shared/core/errors/NotFoundError/NotFoundError';
import { Container } from '@lib/shared/core/utils/Container/Container';
import toString from 'lodash/toString';

const isFinished = ({ status }: Partial<JobModel>): boolean =>
  !!status && JOB_STATUS_FINISHED.includes(status);

const getJob = async (id: string): Promise<Partial<JobModel> | undefined> =>
  (await Container.get(JobImplementation).get({ id })).result ?? undefined;

const stopJob = async (id: string, { workflowName }: Partial<JobModel>): Promise<void> => {
  const client = await getClient();
  workflowName && (await client.stop({ id, workflow: workflowName }));
};

@withContainer()
export class JobImplementation
  extends createEntityResourceImplementation<JobModel>({
    // the job is saved first, so that a running workflow always has one
    afterCreate: async ({ output }) => {
      const { _id, params, workflowName } = output.result ?? {};
      if (_id && workflowName) {
        const id = toString(_id);
        try {
          const client = await getClient();
          await client.run({ id, params, workflow: workflowName });
        } catch (e) {
          await statusUpdate({ error: (e as Error).message, id, status: JOB_STATUS.FAIL });
          throw e;
        }
      }
      return output;
    },

    beforeCreate: async ({ input }) => {
      const { params, workflowName } = input?.form ?? {};
      if (
        !workflowName ||
        !orchestratorConfig.params().workflows.some(({ name }) => name === workflowName)
      ) {
        throw new InvalidArgumentError(`unknown workflow: ${workflowName}`);
      }
      return { form: { params, status: JOB_STATUS.STARTED, workflowName } };
    },

    beforeCreateMany: async () => {
      throw new InvalidArgumentError('jobs have to be created one by one');
    },

    beforeRemove: async ({ input }) => {
      await Promise.all(
        (input?.id ?? []).map(async (id) => {
          const job = await getJob(id);
          job && !isFinished(job) && (await stopJob(id, job));
        }),
      );
      return input;
    },

    // the worker owns the status: callers can only cancel
    beforeUpdate: async ({ input }) => {
      const { id, update } = input ?? {};
      if (!id || update?.status !== JOB_STATUS.CANCELLED) {
        throw new InvalidArgumentError('a job can only be cancelled');
      }
      const job = await getJob(id);
      if (!job) throw new NotFoundError(id);
      if (isFinished(job)) throw new InvalidArgumentError(`job has finished: ${job.status}`);
      await stopJob(id, job);
      return { id, update: { status: JOB_STATUS.CANCELLED } };
    },

    beforeUpdateMany: async () => {
      throw new InvalidArgumentError('jobs have to be cancelled one by one');
    },

    name: JOB_RESOURCE_NAME,
    Resource: Job,
  })
  implements JobImplementationModel {}
