import { type BuildWorkflowParamsModel } from '@lib/backend/orchestrator/utils/buildWorkflow/buildWorkflow.models';

export type OrchestratorConfigModel = {
  /** workflows grouped as shown in the app: the only ones that can be listed and started */
  pipelines: Array<{
    name: string;
    workflows: Array<BuildWorkflowParamsModel<unknown, unknown>>;
  }>;
};
