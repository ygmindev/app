import { WorkerRegistry } from '@lib/backend/orchestrator/utils/WorkerRegistry/WorkerRegistry';
import { withTest } from '@lib/shared/test/utils/withTest/withTest';

const { displayName } = withTest({ WorkerRegistry });

describe(displayName, () => {
  const env = { ...process.env };
  const mockFetch = jest.fn();

  beforeEach(() => {
    process.env.SERVER_RESTATE_ADMIN_URL = 'https://abc123.env.eu.restate.cloud:9070/';
    process.env.SERVER_RESTATE_AUTH_TOKEN = 'key';
    mockFetch.mockReset();
    jest.spyOn(global, 'fetch').mockImplementation(mockFetch);
  });

  afterAll(() => {
    process.env = env;
    jest.restoreAllMocks();
  });

  const reply = (body: unknown): void => {
    mockFetch.mockImplementationOnce(async () => new Response(JSON.stringify(body)));
  };

  test('registers without replacing an existing version', async () => {
    reply({});
    await new WorkerRegistry().register('https://jobs-1.run.app');
    const [[request]] = mockFetch.mock.calls as [[Request]];
    expect(request.url).toBe('https://abc123.env.eu.restate.cloud:9070/deployments');
    expect(await request.json()).toStrictEqual({
      force: false,
      uri: 'https://jobs-1.run.app',
    });
  });

  test('lists the workers that have an address', async () => {
    const created_at = '2026-12-31T00:00:00.000Z';
    reply({
      deployments: [
        { created_at, id: 'dp_1', uri: 'https://jobs-1.run.app/' },
        { arn: 'arn', created_at, id: 'dp_2' },
      ],
    });
    await expect(new WorkerRegistry().list()).resolves.toStrictEqual([
      { created: new Date(created_at), id: 'dp_1', url: 'https://jobs-1.run.app' },
    ]);
  });

  test('is drained once nothing runs on it', async () => {
    reply({ rows: [{ id: 'inv' }] });
    reply({ rows: [] });
    const registry = new WorkerRegistry();
    await expect(registry.isDrained('dp_1')).resolves.toBe(false);
    await expect(registry.isDrained('dp_1')).resolves.toBe(true);
  });
});
