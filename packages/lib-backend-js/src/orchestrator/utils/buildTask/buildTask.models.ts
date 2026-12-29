import { type ExecutionContextModel } from '@lib/model/orchestrator/ExecutionContext/ExecutionContext.models';
import { type PromptArrayModel } from '@lib/model/orchestrator/Prompt/Prompt.models';

export type TaskParamsModel<TParams = unknown, TResult = unknown> = {
  alias?: string;
  context?: ExecutionContextModel;
  description?: string;
  name?: string;
  params?: TParams;
  prompts?: PromptArrayModel<TParams>;

  /** ms: defaults to the timeout of the workflow */
  timeout?: number;

  /** long tasks should stop when `signal` is aborted: otherwise a timeout is not retried */
  task(params: TParams, context?: ExecutionContextModel, signal?: AbortSignal): Promise<TResult>;
};
