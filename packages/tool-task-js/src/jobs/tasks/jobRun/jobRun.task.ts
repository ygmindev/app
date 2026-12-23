import { getAppRoot } from '@lib/backend/file/utils/getAppRoot/getAppRoot';
import { jobsConfig } from '@lib/config/jobs/jobs';
import { ENVIRONMENT } from '@lib/shared/environment/environment.constants';
import { buildTask } from '@tool/task/core/utils/buildTask/buildTask';
import { runCommand } from '@tool/task/core/utils/runCommand/runCommand';
import { JOB_RUN } from '@tool/task/jobs/tasks/jobRun/jobRun.constants';
import {
  type JobRunModel,
  type JobRunParamsModel,
} from '@tool/task/jobs/tasks/jobRun/jobRun.models';
import { selectJobs } from '@tool/task/jobs/utils/selectJobs/selectJobs';
import groupBy from 'lodash/groupBy';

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
    for (const [app, jobs] of Object.entries(groupBy(selected, 'app'))) {
      const { isSuccess } = await runCommand({
        args: ['run', 'python', '-m', app, `--jobs=${jobs.map(({ name }) => name).join(',')}`],
        command: 'uv',
        env: { PYTHONUNBUFFERED: '1' },
        root: await getAppRoot(app),
      });
      if (!isSuccess) failed.push(app);
    }
    if (failed.length) throw new Error(`${JOB_RUN} failed in: ${failed.join(', ')}`);
    return {};
  },
});
