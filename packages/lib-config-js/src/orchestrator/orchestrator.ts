import { pingTask } from '@lib/backend/dev/tasks/pingTask/pingTask.task';
import { PING_WORKFLOW } from '@lib/backend/dev/workflows/pingWorkflow/pingWorkflow.constants';
import { pingWorkflow } from '@lib/backend/dev/workflows/pingWorkflow/pingWorkflow.workflow';
import { type TaskModel } from '@lib/backend/orchestrator/orchestrator.models';
import { type OrchestratorConfigModel } from '@lib/config/orchestrator/orchestrator.models';
import { Config } from '@lib/config/utils/Config/Config';
import { PING } from '@lib/shared/http/http.constants';

export const orchestratorConfig = new Config<OrchestratorConfigModel>({
  params: () => ({
    pipelines: [{ name: PING, workflows: [PING_WORKFLOW] }],

    tasks: { pingTask: pingTask as TaskModel },

    workflows: [pingWorkflow],
  }),
});
