import { type _BuildWorkflowModel } from '@lib/backend/orchestrator/utils/buildWorkflow/_buildWorkflow.models';
import { type StepRuntimeModel } from '@lib/backend/orchestrator/utils/runSteps/runSteps.models';
import { type ExecutionContextModel } from '@lib/model/orchestrator/ExecutionContext/ExecutionContext.models';
import { type WorkflowModel } from '@lib/model/orchestrator/Workflow/Workflow.models';
import { type WorkflowStepModel } from '@lib/model/orchestrator/WorkflowStep/WorkflowStep.models';
import { type ResourceModel } from '@lib/model/resource/Resource/Resource.models';

export type BuildWorkflowParamsModel<
  TParams = void,
  TResult = void,
  TSteps extends Array<unknown> = Array<unknown>,
> = Omit<
  WorkflowModel<TParams, TResult>,
  'context' | keyof ResourceModel | 'lastRunAt' | 'lastRunStatus' | 'steps'
> & {
  steps(
    params: TParams,
    context?: ExecutionContextModel,
  ): Array<WorkflowStepModel<TSteps[number], unknown>>;
};

export type WorkflowRuntimeModel = StepRuntimeModel & {
  id: string;

  isCancelled(e: unknown): boolean;

  uncancellable<TType>(fn: () => Promise<TType>): Promise<TType>;
};

export type WorkflowHandlerModel<TParams = void, TResult = void> = (
  runtime: WorkflowRuntimeModel,
  params: TParams,
  context?: ExecutionContextModel,
) => Promise<TResult>;

/** engine-specific artifact picked up by the worker: do not call it directly */
export type BuildWorkflowModel<TParams = void, TResult = void> = _BuildWorkflowModel<
  TParams,
  TResult
>;
