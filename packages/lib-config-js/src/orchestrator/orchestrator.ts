import { pingTask } from '@lib/backend/dev/tasks/pingTask/pingTask.task';
import { pingWorkflow } from '@lib/backend/dev/workflows/pingWorkflow/pingWorkflow.workflow';
import { type TaskModel } from '@lib/backend/orchestrator/orchestrator.models';
import { sofrWorkflow } from '@lib/backend/quant/workflows/sofrWorkflow/sofrWorkflow.workflow';
import { swapWorkflow } from '@lib/backend/quant/workflows/swapWorkflow/swapWorkflow.workflow';
import { treasuryWorkflow } from '@lib/backend/quant/workflows/treasuryWorkflow/treasuryWorkflow.workflow';
import { type OrchestratorConfigModel } from '@lib/config/orchestrator/orchestrator.models';
import { Config } from '@lib/config/utils/Config/Config';
import { PLATFORM } from '@lib/shared/platform/platform.constants';

export const orchestratorConfig = new Config<OrchestratorConfigModel>({
  params: () => ({
    tasks: { pingTask: pingTask as TaskModel },

    workers: {
      environment: [
        'SERVER_DB_MONGO_NAME',
        'SERVER_DB_MONGO_PASSWORD',
        'SERVER_DB_MONGO_URL',
        'SERVER_DB_MONGO_USERNAME',
        'SERVER_FRED_API_KEY',
        'SERVER_OPENROUTER_SECRET',
        'SERVER_RESTATE_IDENTITY_KEY',
      ],

      registration: { delay: 10_000, retries: 11 },

      workers: [
        {
          // a collection needs about 1.2 GB, mostly for its libraries and a browser
          concurrency: 1,
          cpu: 1,
          image: 'service-job-py',
          memory: 2048,
          name: 'jobs-py',
          platform: PLATFORM.PYTHON,
        },
        {
          concurrency: 80,
          cpu: 1,
          image: 'service-job-js',
          memory: 512,
          name: 'jobs',
          platform: PLATFORM.NODE,
        },
      ],
    },

    workflows: [pingWorkflow, treasuryWorkflow, sofrWorkflow, swapWorkflow],
  }),
});
