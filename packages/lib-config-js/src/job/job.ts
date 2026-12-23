import { fromRoot } from '@lib/backend/file/utils/fromRoot/fromRoot';
import { type JobConfigModel } from '@lib/config/job/job.models';
import { Config } from '@lib/config/utils/Config/Config';

export const jobConfig = new Config<JobConfigModel>({
  params: () => ({
    jobs: [
      { app: 'service_job', cron: '12 19 * * 1-5', name: 'treasury' },
      { app: 'service_job', cron: '12 19 * * 1-5', name: 'sofr' },
      { app: 'service_job', cron: '12 19 * * 1-5', name: 'swap' },
    ],

    timezone: 'America/New_York',

    workflowPathname: fromRoot('.github/workflows/jobs.yaml'),
  }),
});
