import {
  type WorkerRegistryModel,
  type WorkerRegistryParamsModel,
} from '@lib/backend/orchestrator/utils/WorkerRegistry/WorkerRegistry.models';

export type _WorkerRegistryParamsModel = WorkerRegistryParamsModel;

export type _WorkerRegistryModel = WorkerRegistryModel;

export type _DeploymentModel = {
  created_at: string;

  id: string;

  uri?: string;
};
