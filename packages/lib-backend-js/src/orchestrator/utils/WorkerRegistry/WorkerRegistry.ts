import { _WorkerRegistry } from '@lib/backend/orchestrator/utils/WorkerRegistry/_WorkerRegistry';
import {
  type WorkerRegistryModel,
  type WorkerRegistryParamsModel,
} from '@lib/backend/orchestrator/utils/WorkerRegistry/WorkerRegistry.models';

export class WorkerRegistry extends _WorkerRegistry implements WorkerRegistryModel {
  constructor(params: WorkerRegistryParamsModel = {}) {
    super(params);
  }
}
