import { type AppModel, type AppParamsModel } from '@lib/backend/app/utils/App/App.models';
import { type WorkerParamsModel } from '@lib/backend/orchestrator/utils/Worker/Worker.models';
import { type DatabaseConfigModel } from '@lib/config/database/database.models';

export type WorkerAppParamsModel = AppParamsModel &
  Pick<WorkerParamsModel, 'tasks' | 'workflows'> & {
    database(): DatabaseConfigModel;
  };

export type WorkerAppModel = AppModel;
