import { _buildWorkflow } from '@lib/backend/orchestrator/utils/buildWorkflow/_buildWorkflow';
import {
  STATUS_UPDATE,
  WORKFLOW_INTERVAL_DEFAULT,
  WORKFLOW_RETRY_DEFAULT,
  WORKFLOW_TIMEOUT_DEFAULT,
} from '@lib/backend/orchestrator/utils/buildWorkflow/buildWorkflow.constants';
import {
  type BuildWorkflowModel,
  type BuildWorkflowParamsModel,
} from '@lib/backend/orchestrator/utils/buildWorkflow/buildWorkflow.models';
import { runSteps } from '@lib/backend/orchestrator/utils/runSteps/runSteps';
import { JOB_STATUS } from '@lib/model/orchestrator/Job/Job.constants';

// runs inside workflow sandboxes: keep it deterministic and free of node imports
export const buildWorkflow = <
  TParams = void,
  TResult = void,
  TSteps extends Array<unknown> = Array<unknown>,
>({
  execution,
  interval = WORKFLOW_INTERVAL_DEFAULT,
  name,
  retry = WORKFLOW_RETRY_DEFAULT,
  steps,
  timeout = WORKFLOW_TIMEOUT_DEFAULT,
}: BuildWorkflowParamsModel<TParams, TResult, TSteps>): BuildWorkflowModel<TParams, TResult> =>
  _buildWorkflow<TParams, TResult>({
    handler: async (runtime, params, context) => {
      // a child workflow runs as a part of the job of its parent
      const isChild = !!context?.workflowId;
      const workflowId = context?.workflowId ?? runtime.id;
      const updateStatus = async (status: JOB_STATUS, error?: string): Promise<unknown> =>
        isChild
          ? undefined
          : runtime.runTask(STATUS_UPDATE, { error, id: workflowId, status }, { workflowId });

      const result = await (async () => {
        try {
          await updateStatus(JOB_STATUS.RUNNING);
          return await runSteps({
            context: { ...context, workflowId },
            execution,
            params,
            runtime,
            steps,
          });
        } catch (e) {
          await runtime.uncancellable(async () =>
            runtime.isCancelled(e)
              ? updateStatus(JOB_STATUS.CANCELLED)
              : updateStatus(JOB_STATUS.FAIL, (e as Error).message),
          );
          throw e;
        }
      })();
      await runtime.uncancellable(async () => updateStatus(JOB_STATUS.SUCCESS));
      return result as TResult;
    },
    interval,
    name,
    retry,
    timeout,
  });
