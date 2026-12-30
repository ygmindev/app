import { WorkerApp } from '@lib/backend/app/utils/WorkerApp/WorkerApp';
import { orchestratorConfig } from '@lib/config/orchestrator/orchestrator';
import { getWorkflows } from '@lib/config/orchestrator/utils/getWorkflows/getWorkflows';

import { name } from '../package.json';
import { databaseConfig } from './config/database';

const app = new WorkerApp({
  database: () => databaseConfig.params(),
  name,
  tasks: orchestratorConfig.params().tasks,
  workflows: getWorkflows(),
});

await app.run();
