import { type ExecutionContextModel } from '@lib/model/orchestrator/ExecutionContext/ExecutionContext.models';
import { type BootstrappableModel } from '@lib/shared/core/utils/Bootstrappable/Bootstrappable.models';

export type ClientParamsModel = {
  id?: string;
};

export type ExecutionResultModel = {
  id: string;
};

export type RunParamsModel = {
  context?: ExecutionContextModel;

  /** id of the execution: starting the same one again does nothing */
  id?: string;

  params?: unknown;

  workflow: string;
};

export type ScheduleParamsModel = {
  workflow: string;
};

export type StopParamsModel = {
  id: string;

  /** name of the workflow: some engines cannot address an execution by id alone */
  workflow: string;
};

export type ClientModel = BootstrappableModel & {
  run(params: RunParamsModel): Promise<ExecutionResultModel>;

  /** applies the configured schedule of a workflow: does nothing if it is up to date */
  schedule(params: ScheduleParamsModel): Promise<void>;

  /** requests cancellation: does nothing if the execution has finished or does not exist */
  stop(params: StopParamsModel): Promise<void>;
};
