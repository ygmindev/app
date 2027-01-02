import { type HostedContainerModel } from '@lib/backend/container/utils/ContainerHost/ContainerHost.models';
import { type RegisteredWorkerModel } from '@lib/backend/orchestrator/utils/WorkerRegistry/WorkerRegistry.models';

export type StaleWorkersParamsModel = {
  hosted: Array<HostedContainerModel>;

  names: Array<string>;

  registered: Array<RegisteredWorkerModel>;
};

export type StaleWorkersModel = {
  replaced: Array<{ id: string; name: string }>;

  unregistered: Array<string>;
};
