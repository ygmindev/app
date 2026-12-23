import { fromRoot } from '@lib/backend/file/utils/fromRoot/fromRoot';
import { _job } from '@lib/config/job/_job';
import { type _JobConfigModel, type JobConfigModel } from '@lib/config/job/job.models';
import { Config } from '@lib/config/utils/Config/Config';

export const jobConfig = new Config<JobConfigModel, _JobConfigModel>({
  config: _job,

  params: () => ({
    jobs: [
      { app: 'service_job', cron: '00 12 * * 1-5', name: 'treasury' },
      { app: 'service_job', cron: '00 12 * * 1-5', name: 'sofr' },
      { app: 'service_job', cron: '00 12 * * 1-5', name: 'swap' },
    ],

    timezone: 'America/New_York',

    workflowPathname: fromRoot('.github/workflows/jobs.yaml'),
  }),
});
