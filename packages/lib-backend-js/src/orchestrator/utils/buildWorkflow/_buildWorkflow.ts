import {
  _WORKFLOW_ABORT_GRACE,
  _WORKFLOW_INACTIVITY_MARGIN,
  _WORKFLOW_INVOCATION_ID,
  _WORKFLOW_RUN,
  _WORKFLOW_STOP,
} from '@lib/backend/orchestrator/utils/buildWorkflow/_buildWorkflow.constants';
import {
  type _BuildWorkflowModel,
  type _BuildWorkflowParamsModel,
  type _WorkflowInputModel,
} from '@lib/backend/orchestrator/utils/buildWorkflow/_buildWorkflow.models';
import {
  CancelledError,
  handlers,
  internal,
  InvocationIdParser,
  RestatePromise,
  serde,
  TerminalError,
  workflow,
  type WorkflowContext,
  type WorkflowSharedContext,
} from '@restatedev/restate-sdk';

const isSettled = async (promise: Promise<unknown>, timeout: number): Promise<boolean> => {
  let timer: ReturnType<typeof setTimeout> | undefined;
  const settle = (): boolean => true;
  try {
    return await Promise.race([
      promise.then(settle, settle),
      new Promise<boolean>((resolve) => {
        timer = setTimeout(() => resolve(false), timeout);
      }),
    ]);
  } finally {
    clearTimeout(timer);
  }
};

const withTimeout = async <TType>(
  name: string,
  timeout: number,
  signal: AbortSignal,
  fn: (signal: AbortSignal) => Promise<TType>,
): Promise<TType> => {
  const controller = new AbortController();
  const attempt = fn(AbortSignal.any([controller.signal, signal]));
  if (await isSettled(attempt, timeout)) return attempt;
  const error = new Error(`Task "${name}" timed out after ${timeout}ms`);
  controller.abort(error);
  // a retry must not overlap with an attempt that is still running
  if (await isSettled(attempt, _WORKFLOW_ABORT_GRACE)) throw error;
  throw new TerminalError(`${error.message} and did not stop, so it was not retried`);
};

const uncancellable = async <TType>(fn: () => Promise<TType>): Promise<TType> => {
  try {
    return await fn();
  } catch (e) {
    if (e instanceof CancelledError) return fn();
    throw e;
  }
};

const stop = async (ctx: WorkflowSharedContext): Promise<void> => {
  const stopped = ctx.promise<boolean>(_WORKFLOW_STOP);
  if (!(await stopped.peek())) await stopped.resolve(true);
  const id = await ctx.get<string>(_WORKFLOW_INVOCATION_ID);
  id && ctx.cancel(InvocationIdParser.fromString(id));
};

export const _buildWorkflow =
  <TParams = void, TResult = void>({
    handler,
    interval,
    name,
    retry,
    timeout,
  }: _BuildWorkflowParamsModel<TParams, TResult>): _BuildWorkflowModel<TParams, TResult> =>
  (tasks) => {
    const run = async (
      ctx: WorkflowContext,
      { context, params }: _WorkflowInputModel<TParams>,
    ): Promise<TResult> => {
      ctx.set(_WORKFLOW_INVOCATION_ID, ctx.request().id);
      if (await ctx.promise<boolean>(_WORKFLOW_STOP).peek()) throw new CancelledError();
      try {
        return await handler(
          {
            all: (values) => RestatePromise.all(values as Array<RestatePromise<unknown>>),
            id: ctx.key,
            isCancelled: (e) => e instanceof CancelledError,
            runTask: (taskName, taskParams, taskContext) =>
              ctx.run(
                taskName,
                async () => {
                  const task = tasks[taskName];
                  if (!task) throw new TerminalError(`Task "${taskName}" not found`);
                  return withTimeout(
                    taskName,
                    task.timeout ?? timeout,
                    ctx.request().attemptCompletedSignal,
                    async (signal) => task(taskParams, taskContext, signal),
                  );
                },
                { initialRetryInterval: interval, maxRetryAttempts: retry },
              ),
            runWorkflow: (childName, childParams, childContext) =>
              ctx.genericCall<_WorkflowInputModel, unknown>({
                // the default is binary, which loses the parameter
                inputSerde: serde.json as never,
                key: ctx.rand.uuidv4(),
                method: _WORKFLOW_RUN,
                outputSerde: serde.json,
                parameter: { context: childContext, params: childParams },
                service: childName,
              }),
            uncancellable,
          },
          params,
          context,
        );
      } catch (e) {
        if (e instanceof TerminalError || internal.isSuspendedError(e)) throw e;
        throw new TerminalError((e as Error).message);
      }
    };

    const timeoutMax = Math.max(timeout, ...Object.values(tasks).map((v) => v.timeout ?? 0));
    return workflow({
      handlers: {
        run,
        stop: handlers.workflow.shared({ state: { preload: false } }, stop),
      },
      name,
      options: {
        inactivityTimeout: timeoutMax + _WORKFLOW_ABORT_GRACE + _WORKFLOW_INACTIVITY_MARGIN,
      },
    });
  };
