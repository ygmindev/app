import { Database } from '@lib/backend/database/utils/Database/Database';
import { databaseConfig } from '@lib/config/database/database.base';
import {
  JOB_RUN_RESOURCE_NAME,
  JOB_RUN_STATUS,
} from '@lib/model/orchestrator/JobRun/JobRun.constants';
import { JobRun } from '@lib/model/orchestrator/JobRun/JobRun.entity';
import { type JobRunModel } from '@lib/model/orchestrator/JobRun/JobRun.models';
import { logger } from '@lib/shared/logging/utils/Logger/Logger';
import { runCommand } from '@tool/task/core/utils/runCommand/runCommand';
import {
  type GetRunMetaModel,
  type TrackCommandModel,
  type TrackCommandParamsModel,
} from '@tool/task/jobs/utils/trackCommand/trackCommand.models';

const TRIGGERS: Record<string, string> = { schedule: 'schedule', workflow_dispatch: 'manual' };

export const getRunMeta = (env: Record<string, string | undefined>): GetRunMetaModel => {
  const { GITHUB_EVENT_NAME, GITHUB_REPOSITORY, GITHUB_RUN_ID, GITHUB_SERVER_URL } = env;
  return {
    runUrl:
      GITHUB_SERVER_URL && GITHUB_REPOSITORY && GITHUB_RUN_ID
        ? `${GITHUB_SERVER_URL}/${GITHUB_REPOSITORY}/actions/runs/${GITHUB_RUN_ID}`
        : undefined,
    trigger: TRIGGERS[GITHUB_EVENT_NAME ?? ''] ?? 'local',
  };
};

const attempt = async <TType>(
  label: string,
  callback: () => Promise<TType>,
): Promise<TType | undefined> => {
  try {
    return await callback();
  } catch (e) {
    logger.warn(`JobRun: could not ${label} (${(e as Error).name})`);
    return undefined;
  }
};

export const trackCommand = async ({
  command,
  name,
  root,
}: TrackCommandParamsModel): Promise<TrackCommandModel> => {
  const { runUrl, trigger } = getRunMeta(process.env as Record<string, string | undefined>);
  const startedAt = new Date();

  const database = await attempt('connect', async () => {
    const value = new Database({ ...databaseConfig.params(), entities: [JobRun] });
    await value.initialize();
    return value;
  });
  const repository = database?.getRepository<JobRunModel>({ name: JOB_RUN_RESOURCE_NAME });
  const record =
    repository &&
    (await attempt(`record the start of ${name}`, async () =>
      repository.create({
        form: {
          name,
          run_url: runUrl,
          started_at: startedAt,
          status: JOB_RUN_STATUS.RUNNING,
          trigger,
        },
      }),
    ));

  const { isSuccess } = await runCommand({ args: ['-c', command], command: 'sh', root });
  const finishedAt = new Date();
  const status = isSuccess ? JOB_RUN_STATUS.OK : JOB_RUN_STATUS.FAILED;
  logger.info(`job ${name}: ${status}`);

  const id = record?.result?._id;
  if (repository && id) {
    await attempt(`record the result of ${name}`, async () =>
      repository.update({
        id,
        update: {
          duration_ms: finishedAt.getTime() - startedAt.getTime(),
          finished_at: finishedAt,
          status,
        },
      }),
    );
  }
  if (database) await attempt('disconnect', async () => database.cleanUp());

  return { isSuccess };
};
