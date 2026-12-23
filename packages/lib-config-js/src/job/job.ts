import { fromRoot } from '@lib/backend/file/utils/fromRoot/fromRoot';
import { type JobConfigModel } from '@lib/config/job/job.models';
import { Config } from '@lib/config/utils/Config/Config';

// After changing a schedule, run `pnpm run run jobSync` to update the workflow
export const jobConfig = new Config<JobConfigModel>({
  params: () => ({
    jobs: [
      { app: 'service_job', cron: '12 19 * * 1-5', name: 'treasury' },
      { app: 'service_job', cron: '12 19 * * 1-5', name: 'sofr' },
      { app: 'service_job', cron: '12 19 * * 1-5', name: 'swap' },
    ],

    // one for all jobs: GitHub tells a run which cron fired, but not its timezone
    timezone: 'America/New_York',

    workflowPathname: fromRoot('.github/workflows/jobs.yaml'),
  }),
});
