import { type ExecutionContextModel } from '@lib/model/orchestrator/ExecutionContext/ExecutionContext.models';
import { type WORKFLOW_EXECUTION } from '@lib/model/orchestrator/Workflow/Workflow.constants';
import { type WorkflowStepModel } from '@lib/model/orchestrator/WorkflowStep/WorkflowStep.models';

export type StepRuntimeModel = {
  /** waits for operations started by this runtime (engines may need their own combinator to replay) */
  all(values: Array<Promise<unknown>>): Promise<Array<unknown>>;

  /** runs a task, and resolves with its result */
  runTask(name: string, params: unknown, context: ExecutionContextModel): Promise<unknown>;

  /** runs a child workflow to completion, and resolves with its result */
  runWorkflow(name: string, params: unknown, context: ExecutionContextModel): Promise<unknown>;
};

export type RunStepsParamsModel<TParams = unknown> = {
  context?: ExecutionContextModel;
  execution?: WORKFLOW_EXECUTION;
  params: TParams;
  runtime: StepRuntimeModel;
  steps(params: TParams, context?: ExecutionContextModel): Array<WorkflowStepModel>;
};

export type RunStepsModel = Array<unknown>;
