import { type RegisteredWorkerModel } from '@lib/backend/orchestrator/utils/WorkerRegistry/WorkerRegistry.models';

export type StaleWorkersParamsModel = {
  hosted: Array<string>;

  names: Array<string>;

  registered: Array<RegisteredWorkerModel>;
};

export type StaleWorkersModel = {
  replaced: Array<RegisteredWorkerModel>;

  unregistered: Array<string>;
};
