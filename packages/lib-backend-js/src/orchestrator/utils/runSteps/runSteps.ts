import {
  type RunStepsModel,
  type RunStepsParamsModel,
} from '@lib/backend/orchestrator/utils/runSteps/runSteps.models';
import { WORKFLOW_EXECUTION } from '@lib/model/orchestrator/Workflow/Workflow.constants';
import { WORKFLOW_STEP_TYPE } from '@lib/model/orchestrator/WorkflowStep/WorkflowStep.constants';
import { type WorkflowStepModel } from '@lib/model/orchestrator/WorkflowStep/WorkflowStep.models';
import { mapSequence } from '@lib/shared/core/utils/mapSequence/mapSequence';

// runs inside workflow sandboxes: keep it deterministic and free of node imports
export const runSteps = async <TParams = unknown>({
  context,
  execution = WORKFLOW_EXECUTION.SEQUENTIAL,
  params,
  runtime,
  steps,
}: RunStepsParamsModel<TParams>): Promise<RunStepsModel> => {
  // not async: `runtime.all` must receive the promises created by the runtime
  const start = (step: WorkflowStepModel): Promise<unknown> => {
    const contextF = { ...context, ...step.context };
    const paramsF = { ...(params ?? {}), ...(step.params ?? {}) };
    return step.type === WORKFLOW_STEP_TYPE.WORKFLOW
      ? runtime.runWorkflow(step.name, paramsF, contextF)
      : runtime.runTask(step.name, paramsF, contextF);
  };

  const stepsF = steps(params, context);
  return execution === WORKFLOW_EXECUTION.PARALLEL
    ? runtime.all(stepsF.map(start))
    : mapSequence(stepsF.map((step) => async () => start(step)));
};
