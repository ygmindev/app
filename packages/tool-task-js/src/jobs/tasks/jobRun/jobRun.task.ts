import { fromRoot } from '@lib/backend/file/utils/fromRoot/fromRoot';
import { getAppRoot } from '@lib/backend/file/utils/getAppRoot/getAppRoot';
import { jobsConfig } from '@lib/config/jobs/jobs';
import { InvalidArgumentError } from '@lib/shared/core/errors/InvalidArgumentError/InvalidArgumentError';
import { ENVIRONMENT } from '@lib/shared/environment/environment.constants';
import { buildTask } from '@tool/task/core/utils/buildTask/buildTask';
import { runCommand } from '@tool/task/core/utils/runCommand/runCommand';
import { JOB_RUN } from '@tool/task/jobs/tasks/jobRun/jobRun.constants';
import {
  type JobCommandModel,
  type JobRunModel,
  type JobRunParamsModel,
  type SelectJobsModel,
  type SelectJobsParamsModel,
} from '@tool/task/jobs/tasks/jobRun/jobRun.models';
import groupBy from 'lodash/groupBy';

const JOBS_PLACEHOLDER = '{jobs}';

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

export const toCommands = (jobs: SelectJobsModel): Array<JobCommandModel> =>
  Object.values(
    groupBy(jobs, ({ app, command, name }) =>
      command.includes(JOBS_PLACEHOLDER) ? `${app}:${command}` : name,
    ),
  ).map((group) => {
    const [{ app, command }] = group;
    const names = group.map(({ name }) => name).join(',');
    return { app, command: command.replaceAll(JOBS_PLACEHOLDER, names), names };
  });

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
    const failed: Array<string> = [];
    for (const { app, command, names: group } of toCommands(selected)) {
      const { isSuccess } = await runCommand({
        args: ['-c', command],
        command: 'sh',
        root: app ? await getAppRoot(app) : fromRoot(),
      });
      if (!isSuccess) failed.push(group);
    }
    if (failed.length) throw new Error(`${JOB_RUN} failed in: ${failed.join(', ')}`);
    return {};
  },
});
