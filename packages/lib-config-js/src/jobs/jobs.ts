import { fromRoot } from '@lib/backend/file/utils/fromRoot/fromRoot';
import { _jobs } from '@lib/config/jobs/_jobs';
import { type _JobsConfigModel, type JobsConfigModel } from '@lib/config/jobs/jobs.models';
import { Config } from '@lib/config/utils/Config/Config';

export const jobsConfig = new Config<JobsConfigModel, _JobsConfigModel>({
  config: _jobs,

  params: () => ({
    jobs: [
      {
        app: 'service_job',
        command: 'uv run python -u -m service_job.data --service=treasury',
        cron: '00 11 * * 1-5',
        name: 'treasury',
      },
      {
        app: 'service_job',
        command: 'uv run python -u -m service_job.data --service=sofr',
        cron: '00 12 * * 1-5',
        name: 'sofr',
      },
      {
        app: 'service_job',
        command: 'uv run python -u -m service_job.data --service=swap',
        cron: '00 12 * * 1-5',
        name: 'swap',
      },
    ],

    timezone: 'America/New_York',

    workflowPathname: fromRoot('.github/workflows/jobs.yaml'),
  }),
});
