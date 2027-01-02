const mockConnect = jest.fn();
const mockHandler = jest.fn();
const mockWorkflow = jest.fn((tasks: unknown) => ({ name: 'test', tasks }));

jest.mock('@restatedev/restate-sdk', () => ({
  connect: mockConnect,
  createEndpointHandler: mockHandler,
}));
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

  beforeEach(() => {
    Reflect.deleteProperty(process.env, 'SERVER_RESTATE_IDENTITY_KEY');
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

  test('serves HTTP with verified requests when it has the identity key', async () => {
    mockConnect.mockClear();
    mockHandler.mockReturnValue((_request: unknown, response: { end(body: string): void }) =>
      response.end('ok'),
    );
    process.env.SERVER_RESTATE_IDENTITY_KEY = 'publickeyv1_test';
    process.env.PORT = '18099';

    const worker = new Worker({ tasks: {}, workflows: [{ name: 'test', steps: () => [] }] });
    const running = worker.run();
    await new Promise((resolve) => {
      setTimeout(resolve, 50);
    });
    expect(mockHandler.mock.calls[0][0]).toMatchObject({
      bidirectional: false,
      identityKeys: ['publickeyv1_test'],
    });
    expect(mockConnect).not.toHaveBeenCalled();
    const response = await fetch('http://localhost:18099', { headers: { connection: 'close' } });
    await expect(response.text()).resolves.toBe('ok');

    await worker.onCleanUp();
    await running;
    await expect(fetch('http://localhost:18099')).rejects.toThrow();
  });
});
