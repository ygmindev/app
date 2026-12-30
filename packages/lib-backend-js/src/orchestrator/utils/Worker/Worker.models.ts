import { type TaskModel } from '@lib/backend/orchestrator/orchestrator.models';
import { type BuildWorkflowParamsModel } from '@lib/backend/orchestrator/utils/buildWorkflow/buildWorkflow.models';
import { type BootstrappableModel } from '@lib/shared/core/utils/Bootstrappable/Bootstrappable.models';

export type WorkerParamsModel = {
  id?: string;

  /** tasks that the workflows can run, by name */
  tasks: Record<string, TaskModel>;

  workflows: Array<BuildWorkflowParamsModel<unknown, unknown>>;
};

export type WorkerModel = BootstrappableModel & {
  /** serves tasks and workflows: resolves once the worker has shut down */
  run(): Promise<void>;
};
