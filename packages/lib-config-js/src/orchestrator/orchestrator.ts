import { pingTask } from '@lib/backend/dev/tasks/pingTask/pingTask.task';
import { pingWorkflow } from '@lib/backend/dev/workflows/pingWorkflow/pingWorkflow.workflow';
import { type TaskModel } from '@lib/backend/orchestrator/orchestrator.models';
import { sofrWorkflow } from '@lib/backend/quant/workflows/sofrWorkflow/sofrWorkflow.workflow';
import { swapWorkflow } from '@lib/backend/quant/workflows/swapWorkflow/swapWorkflow.workflow';
import { treasuryWorkflow } from '@lib/backend/quant/workflows/treasuryWorkflow/treasuryWorkflow.workflow';
import { type OrchestratorConfigModel } from '@lib/config/orchestrator/orchestrator.models';
import { Config } from '@lib/config/utils/Config/Config';

export const orchestratorConfig = new Config<OrchestratorConfigModel>({
  params: () => ({
    tasks: { pingTask: pingTask as TaskModel },

    workflows: [pingWorkflow, treasuryWorkflow, sofrWorkflow, swapWorkflow],
  }),
});
