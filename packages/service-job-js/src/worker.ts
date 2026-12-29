import { WorkerApp } from '@lib/backend/app/utils/WorkerApp/WorkerApp';
import { pingTask } from '@lib/backend/dev/tasks/pingTask/pingTask.task';
import { type TaskModel } from '@lib/backend/orchestrator/orchestrator.models';
import { getWorkflows } from '@lib/config/orchestrator/utils/getWorkflows/getWorkflows';

import { name } from '../package.json';
import { databaseConfig } from './config/database';

const app = new WorkerApp({
  database: () => databaseConfig.params(),
  name,
  tasks: { pingTask: pingTask as TaskModel },
  workflows: getWorkflows(),
});

export const { cleanUp } = app;
await app.run();
