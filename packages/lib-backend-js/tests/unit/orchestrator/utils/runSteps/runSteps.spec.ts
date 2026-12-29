import { runSteps } from '@lib/backend/orchestrator/utils/runSteps/runSteps';
import { WORKFLOW_EXECUTION } from '@lib/model/orchestrator/Workflow/Workflow.constants';
import { WORKFLOW_STEP_TYPE } from '@lib/model/orchestrator/WorkflowStep/WorkflowStep.constants';
import { withTest } from '@lib/shared/test/utils/withTest/withTest';

const { displayName } = withTest({ runSteps });

const tick = async (): Promise<void> => new Promise((resolve) => setTimeout(resolve, 5));

const createRuntime = (events: Array<string> = []) => {
  const run = async (name: string): Promise<string> => {
    events.push(`start ${name}`);
    await tick();
    events.push(`end ${name}`);
    return name;
  };
  return {
    all: jest.fn(async (values: Array<Promise<unknown>>) => Promise.all(values)),
    runTask: jest.fn(run),
    runWorkflow: jest.fn(run),
  };
};

describe(displayName, () => {
  const steps = () => [{ name: 'a' }, { name: 'b', type: WORKFLOW_STEP_TYPE.WORKFLOW }];

  test('runs steps one after the other by default, in order', async () => {
    const events: Array<string> = [];
    const result = await runSteps({ params: {}, runtime: createRuntime(events), steps });
    expect(result).toStrictEqual(['a', 'b']);
    expect(events).toStrictEqual(['start a', 'end a', 'start b', 'end b']);
  });

  test('runs parallel steps together, and waits for child workflows', async () => {
    const events: Array<string> = [];
    const runtime = createRuntime(events);
    const result = await runSteps({
      execution: WORKFLOW_EXECUTION.PARALLEL,
      params: {},
      runtime,
      steps,
    });
    expect(result).toStrictEqual(['a', 'b']);
    expect(events).toStrictEqual(['start a', 'start b', 'end a', 'end b']);
    expect(runtime.all).toHaveBeenCalledTimes(1);
  });

  test('hands the promises of the runtime to its own combinator, unwrapped', async () => {
    const value = Promise.resolve('a');
    const runtime = { ...createRuntime(), runTask: jest.fn(() => value) };
    await runSteps({
      execution: WORKFLOW_EXECUTION.PARALLEL,
      params: {},
      runtime,
      steps: () => [{ name: 'a' }],
    });
    expect(runtime.all.mock.calls[0][0][0]).toBe(value);
  });

  test('merges workflow params and context into each step, and the step wins', async () => {
    const runtime = createRuntime();
    await runSteps({
      context: { app: 'parent', root: '/root' },
      params: { app: 'parent', watch: true },
      runtime,
      steps: () => [
        { name: 'a', type: WORKFLOW_STEP_TYPE.WORKFLOW },
        { context: { app: 'child' }, name: 'b', params: { app: 'child' } },
      ],
    });
    expect(runtime.runWorkflow).toHaveBeenCalledWith(
      'a',
      { app: 'parent', watch: true },
      { app: 'parent', root: '/root' },
    );
    expect(runtime.runTask).toHaveBeenCalledWith(
      'b',
      { app: 'child', watch: true },
      { app: 'child', root: '/root' },
    );
  });

  test('stops at the first failure when sequential', async () => {
    const runtime = createRuntime();
    runtime.runTask.mockRejectedValueOnce(new Error('boom'));
    await expect(runSteps({ params: {}, runtime, steps })).rejects.toThrow('boom');
    expect(runtime.runWorkflow).not.toHaveBeenCalled();
  });
});
