import { type TaskModel } from '@lib/backend/orchestrator/orchestrator.models';
import { type BuildWorkflowParamsModel } from '@lib/backend/orchestrator/utils/buildWorkflow/buildWorkflow.models';

export type OrchestratorConfigModel = {
  pipelines: Array<{
    name: string;
    workflows: Array<BuildWorkflowParamsModel<unknown, unknown>>;
  }>;

  tasks: Record<string, TaskModel>;
};
