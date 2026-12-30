import { type TaskModel } from '@lib/backend/orchestrator/orchestrator.models';
import { type WorkflowHandlerModel } from '@lib/backend/orchestrator/utils/buildWorkflow/buildWorkflow.models';
import { type ExecutionContextModel } from '@lib/model/orchestrator/ExecutionContext/ExecutionContext.models';
import {
  type WorkflowContext,
  type WorkflowDefinition,
  type WorkflowSharedContext,
} from '@restatedev/restate-sdk';

export type _BuildWorkflowParamsModel<TParams = void, TResult = void> = {
  handler: WorkflowHandlerModel<TParams, TResult>;
  interval: number;
  name: string;
  retry: number;
  timeout: number;
};

export type _WorkflowInputModel<TParams = unknown> = {
  context?: ExecutionContextModel;
  params: TParams;
};

export type _WorkflowHandlersModel<TParams = void, TResult = void> = {
  run(ctx: WorkflowContext, input: _WorkflowInputModel<TParams>): Promise<TResult>;
  stop(ctx: WorkflowSharedContext): Promise<void>;
};

export type _BuildWorkflowModel<TParams = void, TResult = void> = (
  tasks: Record<string, TaskModel>,
) => WorkflowDefinition<string, _WorkflowHandlersModel<TParams, TResult>>;
