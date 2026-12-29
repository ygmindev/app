import { type TaskModel } from '@lib/backend/orchestrator/orchestrator.models';
import { type TaskParamsModel } from '@lib/backend/orchestrator/utils/buildTask/buildTask.models';
import { cleanObject } from '@lib/shared/core/utils/cleanObject/cleanObject.base';
import { merge } from '@lib/shared/core/utils/merge/merge';

/**
 * Tasks of a worker run concurrently in one process, so this must not touch process-wide state.
 * `@tool/task` adds prompts, the working directory and the environment for the CLI.
 */
export const buildTask = <TParams = unknown, TResult = unknown>({
  alias,
  context,
  description,
  name,
  params,
  prompts,
  task: fn,
  timeout,
}: TaskParamsModel<TParams, TResult>): TaskModel<TParams, TResult> => {
  const runner: TaskModel<TParams, TResult> = async (paramsOverrides, contextOverrides, signal) =>
    fn(
      merge([cleanObject(paramsOverrides), params]) as TParams,
      merge([cleanObject(contextOverrides), context]),
      signal,
    );
  return Object.assign(runner, { alias, description, prompts, taskName: name, timeout });
};
