import { App } from '@lib/backend/app/utils/App/App';
import {
  type WorkerAppModel,
  type WorkerAppParamsModel,
} from '@lib/backend/app/utils/WorkerApp/WorkerApp.models';
import { Worker } from '@lib/backend/orchestrator/utils/Worker/Worker';
import { type WorkerParamsModel } from '@lib/backend/orchestrator/utils/Worker/Worker.models';
import { initialize } from '@lib/backend/setup/utils/initialize/initialize';
import { type DatabaseConfigModel } from '@lib/config/database/database.models';
import { logger } from '@lib/shared/logging/utils/Logger/Logger';

export class WorkerApp extends App implements WorkerAppModel {
  databaseConfig: () => DatabaseConfigModel;
  worker?: Worker;
  workerParams: WorkerParamsModel;

  constructor({ database, name, tasks, workflows }: WorkerAppParamsModel) {
    super({ name });
    this.databaseConfig = database;
    this.workerParams = { tasks, workflows };
  }

  async cleanUp(): Promise<void> {
    await this.worker?.cleanUp();
  }

  async initialize(): Promise<void> {
    await initialize({ database: () => this.databaseConfig() });
    this.worker = new Worker(this.workerParams);
    await this.worker.initialize();
  }

  async run(): Promise<void> {
    await this.initialize();
    try {
      await this.worker?.run();
    } catch (e) {
      logger.fail(e as Error);
      process.exitCode = 1;
    } finally {
      await this.cleanUp();
    }
  }
}
