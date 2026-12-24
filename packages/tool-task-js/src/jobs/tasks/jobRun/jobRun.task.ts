import { Database } from '@lib/backend/database/utils/Database/Database';
import { fromRoot } from '@lib/backend/file/utils/fromRoot/fromRoot';
import { getAppRoot } from '@lib/backend/file/utils/getAppRoot/getAppRoot';
import { databaseConfig } from '@lib/config/database/database.base';
import { jobsConfig } from '@lib/config/jobs/jobs';
import {
  JOB_RUN_RESOURCE_NAME,
  JOB_RUN_STATUS,
} from '@lib/model/orchestrator/JobRun/JobRun.constants';
import { JobRun } from '@lib/model/orchestrator/JobRun/JobRun.entity';
import { type JobRunModel as JobRunEntityModel } from '@lib/model/orchestrator/JobRun/JobRun.models';
import { InvalidArgumentError } from '@lib/shared/core/errors/InvalidArgumentError/InvalidArgumentError';
import { ENVIRONMENT } from '@lib/shared/environment/environment.constants';
import { logger } from '@lib/shared/logging/utils/Logger/Logger';
import { buildTask } from '@tool/task/core/utils/buildTask/buildTask';
import { runCommand } from '@tool/task/core/utils/runCommand/runCommand';
import { JOB_RUN } from '@tool/task/jobs/tasks/jobRun/jobRun.constants';
import {
  type GetRunMetaModel,
  type JobRunModel,
  type JobRunParamsModel,
  type RunTrackedParamsModel,
  type SelectJobsModel,
  type SelectJobsParamsModel,
} from '@tool/task/jobs/tasks/jobRun/jobRun.models';

const TRIGGERS: Record<string, string> = { schedule: 'schedule', workflow_dispatch: 'manual' };

export const selectJobs = ({ jobs, names, schedule }: SelectJobsParamsModel): SelectJobsModel => {
  const namesF = (names ?? '')
    .split(',')
    .map((v) => v.trim())
    .filter(Boolean);
  const unknown = namesF.filter((name) => !jobs.some((job) => job.name === name));
  if (unknown.length) {
    const available = jobs.map(({ name }) => name).join(', ');
    throw new InvalidArgumentError(`unknown jobs: ${unknown.join(', ')} (available: ${available})`);
  }
  const selected = namesF.length
    ? jobs.filter(({ name }) => namesF.includes(name))
    : schedule
      ? jobs.filter(({ cron }) => cron === schedule)
      : jobs;
  if (!selected.length) {
    throw new InvalidArgumentError(
      schedule ? `no job is scheduled at "${schedule}"` : 'no jobs registered',
    );
  }
  return selected;
};

/** Where a run came from, read from the GitHub Actions environment. */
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

/** Tracking must never stop or fail a job, so errors are only logged. */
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

const MAX_DETAIL_LENGTH = 500;

/** The last non-empty line of a command's output, which for a failure is usually the reason. */
export const getDetail = (output: string): string | undefined =>
  output
    .split('\n')
    .map((line) => line.trim())
    .filter(Boolean)
    .at(-1)
    ?.slice(0, MAX_DETAIL_LENGTH);

/**
 * Runs one command and records it as a `JobRun`. Exit code 0 is ok, anything else is failed.
 * The command's output is not stored, so it can't leak into the database.
 */
const runTracked = async ({
  command,
  name,
  repository,
  root,
}: RunTrackedParamsModel): Promise<boolean> => {
  const { runUrl, trigger } = getRunMeta(process.env as Record<string, string | undefined>);
  const startedAt = new Date();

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

  const { isSuccess, output } = await runCommand({ args: ['-c', command], command: 'sh', root });
  const finishedAt = new Date();
  const detail = isSuccess ? undefined : getDetail(output);
  const status = isSuccess ? JOB_RUN_STATUS.OK : JOB_RUN_STATUS.FAILED;
  logger.info(`job ${name}: ${status}`);

  const id = record?.result?._id;
  if (repository && id) {
    await attempt(`record the result of ${name}`, async () =>
      repository.update({
        id,
        update: {
          detail,
          duration_ms: finishedAt.getTime() - startedAt.getTime(),
          finished_at: finishedAt,
          status,
        },
      }),
    );
  }

  return isSuccess;
};

export const jobRun = buildTask<JobRunParamsModel, JobRunModel>({
  context: {
    environment: ENVIRONMENT.DEVELOPMENT,
  },

  description:
    'Run the jobs in @lib/config/jobs: --jobs=a,b, or those on a --schedule (cron), or all. ' +
    'Fails if any job fails.',

  name: JOB_RUN,

  prompts: [
    { isOptional: true, key: 'jobs' },
    { isOptional: true, key: 'schedule' },
  ],

  task: async ({ jobs: names, schedule }) => {
    const selected = selectJobs({ jobs: jobsConfig.params().jobs, names, schedule });

    // one connection for the whole run; if it can't be opened, the jobs still run untracked
    const database = await attempt('connect', async () => {
      const value = new Database({ ...databaseConfig.params(), entities: [JobRun] });
      await value.initialize();
      return value;
    });
    const repository = database?.getRepository<JobRunEntityModel>({
      name: JOB_RUN_RESOURCE_NAME,
    });

    const failed: Array<string> = [];
    try {
      for (const { app, command, name } of selected) {
        const isSuccess = await runTracked({
          command,
          name,
          repository,
          root: app ? await getAppRoot(app) : fromRoot(),
        });
        if (!isSuccess) failed.push(name);
      }
    } finally {
      if (database) await attempt('disconnect', async () => database.cleanUp());
    }

    if (failed.length) throw new Error(`${JOB_RUN} failed in: ${failed.join(', ')}`);
    return {};
  },
});
