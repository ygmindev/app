import { PING_TASK } from '@lib/backend/dev/tasks/pingTask/pingTask.constants';
import { PING_WORKFLOW } from '@lib/backend/dev/workflows/pingWorkflow/pingWorkflow.constants';
import { type PingWorkflowParamsModel } from '@lib/backend/dev/workflows/pingWorkflow/pingWorkflow.models';
import { type BuildWorkflowParamsModel } from '@lib/backend/orchestrator/utils/buildWorkflow/buildWorkflow.models';

export const pingWorkflow: BuildWorkflowParamsModel<
  PingWorkflowParamsModel,
  void,
  [PingWorkflowParamsModel]
> = {
  name: PING_WORKFLOW,

  prompts: [{ key: 'test' }],

  steps: (params, context) => [{ name: PING_TASK, params }],
};
