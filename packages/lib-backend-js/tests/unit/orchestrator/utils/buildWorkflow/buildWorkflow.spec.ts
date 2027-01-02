import { type _WorkflowInputModel } from '@lib/backend/orchestrator/utils/buildWorkflow/_buildWorkflow.models';
import { buildWorkflow } from '@lib/backend/orchestrator/utils/buildWorkflow/buildWorkflow';
import { type BuildWorkflowModel } from '@lib/backend/orchestrator/utils/buildWorkflow/buildWorkflow.models';
import { JOB_STATUS } from '@lib/model/orchestrator/Job/Job.constants';
import { WORKFLOW_STEP_TYPE } from '@lib/model/orchestrator/WorkflowStep/WorkflowStep.constants';
import { withTest } from '@lib/shared/test/utils/withTest/withTest';
import { CancelledError, serde, TerminalError } from '@restatedev/restate-sdk';

const { displayName } = withTest({ buildWorkflow });

const tasks = {
  build: jest.fn() as jest.Mock & { timeout?: number },
  statusUpdate: jest.fn(),
};

const mockCtx = {
  genericCall: jest.fn(),
  key: 'id',
  promise: jest.fn(),
  rand: { uuidv4: (): string => 'childId' },
  request: (): { attemptCompletedSignal: AbortSignal; id: string } => ({
    attemptCompletedSignal: new AbortController().signal,
    id: 'invocationId',
  }),
  run: jest.fn(),
  set: jest.fn(),
};

const run = async <TParams, TResult>(
  workflow: BuildWorkflowModel<TParams, TResult>,
  input: Partial<_WorkflowInputModel> = {},
): Promise<TResult> => {
  const { workflow: handlers } = workflow(tasks) as unknown as {
    workflow: { run(ctx: unknown, input: unknown): Promise<TResult> };
  };
  return handlers.run(mockCtx, input);
};

const statuses = (): Array<unknown> =>
  tasks.statusUpdate.mock.calls.map(([{ error, id, status }]) => [id, status, error]);

describe(displayName, () => {
  beforeEach(() => {
    jest.resetAllMocks();
    tasks.build.mockResolvedValue('build');
    mockCtx.genericCall.mockResolvedValue('child');
    mockCtx.promise.mockReturnValue({ peek: async () => undefined });
    mockCtx.run.mockImplementation(async (_name: string, fn: () => Promise<unknown>) => fn());
  });

  test('runs tasks and child workflows with the workflow id, then reports success', async () => {
    const workflow = buildWorkflow<{ app: string }, Array<string>>({
      name: 'test',
      steps: () => [{ name: 'build' }, { name: 'child', type: WORKFLOW_STEP_TYPE.WORKFLOW }],
    });
    await expect(
      run(workflow, { context: { root: '/' }, params: { app: 'a' } }),
    ).resolves.toStrictEqual(['build', 'child']);

    const context = { root: '/', workflowId: 'id' };
    expect(tasks.build.mock.calls).toStrictEqual([
      [{ app: 'a' }, context, expect.any(AbortSignal)],
    ]);
    expect(mockCtx.genericCall).toHaveBeenCalledWith({
      inputSerde: serde.json,
      key: 'childId',
      method: 'run',
      outputSerde: serde.json,
      parameter: { context, params: { app: 'a' } },
      service: 'child',
    });
    expect(statuses()).toStrictEqual([
      ['id', JOB_STATUS.RUNNING, undefined],
      ['id', JOB_STATUS.SUCCESS, undefined],
    ]);
  });

  test('runs a child workflow as a part of the job of its parent', async () => {
    const workflow = buildWorkflow({ name: 'test', steps: () => [{ name: 'build' }] });
    await run(workflow, { context: { workflowId: 'parentId' } });
    expect(tasks.build.mock.calls[0][1]).toStrictEqual({ workflowId: 'parentId' });
    expect(tasks.statusUpdate).not.toHaveBeenCalled();
  });

  test('reports a failure once, and fails without being retried by the engine', async () => {
    tasks.build.mockRejectedValue(new Error('boom'));
    const workflow = buildWorkflow({ name: 'test', steps: () => [{ name: 'build' }] });
    const error = await run(workflow).catch((e: unknown) => e);
    expect(error).toBeInstanceOf(TerminalError);
    expect((error as Error).message).toBe('boom');
    expect(statuses()).toStrictEqual([
      ['id', JOB_STATUS.RUNNING, undefined],
      ['id', JOB_STATUS.FAIL, 'boom'],
    ]);
  });

  test('still reports its status when cancelled meanwhile', async () => {
    mockCtx.run
      .mockRejectedValueOnce(new CancelledError())
      .mockRejectedValueOnce(new CancelledError());
    const workflow = buildWorkflow({ name: 'test', steps: () => [{ name: 'build' }] });
    await expect(run(workflow)).rejects.toBeInstanceOf(CancelledError);
    expect(statuses()).toStrictEqual([['id', JOB_STATUS.CANCELLED, undefined]]);
  });

  test('does not start when it has been stopped before', async () => {
    mockCtx.promise.mockReturnValue({ peek: async () => true });
    const workflow = buildWorkflow({ name: 'test', steps: () => [{ name: 'build' }] });
    await expect(run(workflow)).rejects.toBeInstanceOf(CancelledError);
    expect(tasks.build).not.toHaveBeenCalled();
  });

  test('passes retries to the engine, with defaults', async () => {
    await run(buildWorkflow({ name: 'test', steps: () => [] }));
    expect(mockCtx.run.mock.lastCall?.[2]).toStrictEqual({
      initialRetryInterval: 1000,
      maxRetryAttempts: 3,
    });
    await run(buildWorkflow({ interval: 5, name: 'test', retry: 1, steps: () => [] }));
    expect(mockCtx.run.mock.lastCall?.[2]).toStrictEqual({
      initialRetryInterval: 5,
      maxRetryAttempts: 1,
    });
  });

  test('times out an attempt, and retries it only once it has stopped', async () => {
    tasks.build.mockImplementation(
      async (_params: unknown, _context: unknown, signal: AbortSignal) =>
        new Promise((_resolve, reject) => {
          signal.addEventListener('abort', () => reject(signal.reason as Error));
        }),
    );
    let error: unknown;
    mockCtx.run.mockImplementation(async (name: string, fn: () => Promise<unknown>) =>
      fn().catch((e: unknown) => {
        name === 'build' && (error = e);
        throw e;
      }),
    );
    const workflow = buildWorkflow({ name: 'test', steps: () => [{ name: 'build' }], timeout: 5 });
    await expect(run(workflow)).rejects.toThrow('Task "build" timed out after 5ms');
    expect(error).not.toBeInstanceOf(TerminalError);
  });

  test('does not retry an attempt that ignores its timeout, which a task can set', async () => {
    jest.useFakeTimers();
    try {
      tasks.build.mockReturnValue(new Promise(() => {}));
      tasks.build.timeout = 7;
      const workflow = buildWorkflow({ name: 'test', steps: () => [{ name: 'build' }] });
      const result = run(workflow).catch((e: unknown) => e);
      await jest.advanceTimersByTimeAsync(10e3);
      const error = await result;
      expect(error).toBeInstanceOf(TerminalError);
      expect((error as Error).message).toMatch('timed out after 7ms and did not stop');
    } finally {
      tasks.build.timeout = undefined;
      jest.useRealTimers();
    }
  });
});
