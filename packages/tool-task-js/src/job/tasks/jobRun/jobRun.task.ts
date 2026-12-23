import { filterNil } from '@lib/shared/core/utils/filterNil/filterNil';
import { ENVIRONMENT } from '@lib/shared/environment/environment.constants';
import { appPrompt } from '@tool/task/core/utils/appPrompt/appPrompt';
import { buildTask } from '@tool/task/core/utils/buildTask/buildTask';
import { runCommand } from '@tool/task/core/utils/runCommand/runCommand';
import { JOB_RUN } from '@tool/task/job/tasks/jobRun/jobRun.constants';
import {
  type JobRunModel,
  type JobRunParamsModel,
} from '@tool/task/job/tasks/jobRun/jobRun.models';

export const jobRun = buildTask<JobRunParamsModel, JobRunModel>({
  context: {
    environment: ENVIRONMENT.DEVELOPMENT,
  },

  description:
    'Run jobs from a Python service (--app=service_job) by --jobs=a,b or --cadence=daily. ' +
    'Fails if any job fails.',

  name: JOB_RUN,

  prompts: [
    appPrompt({ patterns: [/service-job-py$/] }),
    { isOptional: true, key: 'jobs' },
    { isOptional: true, key: 'cadence' },
  ],

  // which jobs exist and what counts as a failure is up to the service's `__main__.py`
  task: async ({ app, cadence, jobs }, context) => {
    const { isSuccess } = await runCommand({
      args: filterNil([
        ...['run', 'python', '-m', app],
        jobs && `--jobs=${jobs}`,
        cadence && `--cadence=${cadence}`,
      ]),
      command: 'uv',
      env: { PYTHONUNBUFFERED: '1' },
      root: context?.root,
    });
    if (!isSuccess) throw new Error(`${JOB_RUN} failed: see the job output above`);
    return {};
  },
});
