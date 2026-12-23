import { jobConfig } from '@lib/config/job/job';
import { logger } from '@lib/shared/logging/utils/Logger/Logger';
import { buildTask } from '@tool/task/core/utils/buildTask/buildTask';
import { JOB_DISPATCH } from '@tool/task/job/tasks/jobDispatch/jobDispatch.constants';
import {
  type JobDispatchModel,
  type JobDispatchParamsModel,
} from '@tool/task/job/tasks/jobDispatch/jobDispatch.models';
import { jobRun } from '@tool/task/job/tasks/jobRun/jobRun.task';
import { selectJobs } from '@tool/task/job/utils/selectJobs/selectJobs';
import groupBy from 'lodash/groupBy';

export const jobDispatch = buildTask<JobDispatchParamsModel, JobDispatchModel>({
  description:
    'Run the jobs in @lib/config/job by --jobs=a,b or by the --schedule (cron) that fired. ' +
    'Fails if any job fails.',

  name: JOB_DISPATCH,

  prompts: [
    { isOptional: true, key: 'jobs' },
    { isOptional: true, key: 'schedule' },
  ],

  task: async ({ jobs: names, schedule }, context) => {
    const selected = selectJobs({ jobs: jobConfig.params().jobs, names, schedule });
    const failed: Array<string> = [];
    // one app at a time, each with all of its jobs so they share a process
    for (const [app, jobs] of Object.entries(groupBy(selected, 'app'))) {
      try {
        await jobRun(
          { app, jobs: jobs.map(({ name }) => name).join(',') },
          { environment: context?.environment },
        );
      } catch (e) {
        logger.error(e as Error);
        failed.push(app);
      }
    }
    if (failed.length) throw new Error(`${JOB_DISPATCH} failed in: ${failed.join(', ')}`);
    return {};
  },
});
