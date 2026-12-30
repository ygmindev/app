const mockConnect = jest.fn();
const mockWorkflow = jest.fn((tasks: unknown) => ({ name: 'test', tasks }));

jest.mock('@restatedev/restate-sdk', () => ({ connect: mockConnect }));
jest.mock('@lib/backend/orchestrator/utils/buildWorkflow/buildWorkflow', () => ({
  buildWorkflow: () => mockWorkflow,
}));

import { LocalStorage } from '@lib/backend/core/utils/LocalStorage/LocalStorage';
import { type TaskModel } from '@lib/backend/orchestrator/orchestrator.models';
import { Worker } from '@lib/backend/orchestrator/utils/Worker/Worker';
import { Container } from '@lib/shared/core/utils/Container/Container';
import { withTest } from '@lib/shared/test/utils/withTest/withTest';

const { displayName } = withTest({ Worker });

describe(displayName, () => {
  const env = { ...process.env };

  afterAll(() => {
    process.env = env;
  });

  test('serves workflows until cleaned up, with the workflow id as log namespace', async () => {
    process.env.RESTATE_CONNECT_KEY = 'key';
    const shutdown = jest.fn();
    mockConnect.mockReturnValue({ ready: Promise.resolve(), shutdown });
    const run = jest.fn(async (_params: unknown) => Container.get(LocalStorage).get('ns'));
    const task: TaskModel = Object.assign(async (params: unknown) => run(params), { timeout: 5 });

    const worker = new Worker({ tasks: { task }, workflows: [{ name: 'test', steps: () => [] }] });
    const [[tasks]] = mockWorkflow.mock.calls as unknown as [[Record<string, TaskModel>]];
    expect(Object.keys(tasks)).toStrictEqual(['task', 'statusUpdate']);
    await expect(tasks.task({ a: 1 }, { workflowId: 'id' })).resolves.toBe('id');
    expect(run).toHaveBeenCalledWith({ a: 1 });
    expect(tasks.task.timeout).toBe(5);

    const onStopped = jest.fn();
    const running = worker.run().then(onStopped);
    await new Promise((resolve) => {
      setTimeout(resolve, 10);
    });
    expect(mockConnect.mock.calls[0][0].services).toStrictEqual([{ name: 'test', tasks }]);
    expect(onStopped).not.toHaveBeenCalled();

    await worker.onCleanUp();
    await running;
    expect(shutdown).toHaveBeenCalledTimes(1);
  });
});
