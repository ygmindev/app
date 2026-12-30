import { WorkerApp } from '@lib/backend/app/utils/WorkerApp/WorkerApp';
import { orchestratorConfig } from '@lib/config/orchestrator/orchestrator';

import { name } from '../package.json';
import { databaseConfig } from './config/database';

const { tasks, workflows } = orchestratorConfig.params();

const app = new WorkerApp({
  database: () => databaseConfig.params(),
  name,
  tasks,
  workflows,
});

await app.run();
