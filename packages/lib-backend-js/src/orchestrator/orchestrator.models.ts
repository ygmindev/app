import { type ExecutionContextModel } from '@lib/model/orchestrator/ExecutionContext/ExecutionContext.models';

export type TaskModel<TParams = unknown, TResult = unknown> = ((
  params: TParams,
  context?: ExecutionContextModel,

  /** aborted when the task has to stop: it timed out, or its workflow was cancelled */
  signal?: AbortSignal,
) => Promise<TResult>) & {
  /** ms: defaults to the timeout of the workflow */
  timeout?: number;
};
