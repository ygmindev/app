import { Config } from '@lib/config/utils/Config/Config';
import { type WorkerConfigModel } from '@lib/config/worker/worker.models';
import { PLATFORM } from '@lib/shared/platform/platform.constants';

export const workerConfig = new Config<WorkerConfigModel>({
  params: () => ({
    environment: [
      'RESTATE_CONNECT_KEY',
      'SERVER_DB_MONGO_NAME',
      'SERVER_DB_MONGO_PASSWORD',
      'SERVER_DB_MONGO_URL',
      'SERVER_DB_MONGO_USERNAME',
      'SERVER_FRED_API_KEY',
    ],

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
