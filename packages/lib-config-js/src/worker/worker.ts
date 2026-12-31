import { Config } from '@lib/config/utils/Config/Config';
import { type WorkerConfigModel } from '@lib/config/worker/worker.models';
import { PLATFORM } from '@lib/shared/platform/platform.constants';

export const workerConfig = new Config<WorkerConfigModel>({
  params: () => ({
    registration: { delay: 10_000, retries: 11 },

    startup: { interval: 5_000, timeout: 15 * 60_000 },

    workers: [
      {
        cpu: 0.5,
        image: 'service-job-py',
        memory: 512,
        name: 'jobs-py',
        platform: PLATFORM.PYTHON,
      },
      {
        cpu: 0.5,
        image: 'service-job-js',
        memory: 512,
        name: 'jobs',
        platform: PLATFORM.NODE,
      },
    ],
  }),
});
