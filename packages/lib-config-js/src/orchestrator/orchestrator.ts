import { pingWorkflow } from '@lib/backend/dev/workflows/pingWorkflow/pingWorkflow.workflow';
import { type OrchestratorConfigModel } from '@lib/config/orchestrator/orchestrator.models';
import { Config } from '@lib/config/utils/Config/Config';
import { PING } from '@lib/shared/http/http.constants';

export const orchestratorConfig = new Config<OrchestratorConfigModel>({
  params: () => ({
    pipelines: [{ name: PING, workflows: [pingWorkflow] }],
  }),
});
