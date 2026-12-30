import { type TaskModel } from '@lib/backend/orchestrator/orchestrator.models';
import { type BuildWorkflowParamsModel } from '@lib/backend/orchestrator/utils/buildWorkflow/buildWorkflow.models';

export type OrchestratorConfigModel = {
  tasks: Record<string, TaskModel>;

  workflows: Array<BuildWorkflowParamsModel<unknown, unknown>>;
};
