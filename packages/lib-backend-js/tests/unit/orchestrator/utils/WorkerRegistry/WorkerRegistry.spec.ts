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
    await new WorkerRegistry().register('jobs-1');
    const [[request]] = mockFetch.mock.calls as [[Request]];
    expect(request.url).toBe('https://abc123.env.eu.restate.cloud:9070/deployments');
    expect(await request.json()).toStrictEqual({
      force: false,
      uri: 'https://tunnel.eu.restate.cloud:9080/abc123/jobs-1/http/in-process/9080/',
    });
  });

  test('rejects an admin URL that is not from Restate Cloud', () => {
    process.env.SERVER_RESTATE_ADMIN_URL = 'https://admin.test:9070';
    expect(() => new WorkerRegistry()).toThrow('SERVER_RESTATE_ADMIN_URL');
  });

  test('lists only workers that connect to Restate', async () => {
    const created_at = '2026-12-31T00:00:00.000Z';
    reply({
      deployments: [
        {
          created_at,
          id: 'dp_1',
          uri: 'https://tunnel.eu.restate.cloud:9080/abc123/jobs-1/http/in-process/9080/',
        },
        { created_at, id: 'dp_2', uri: 'https://example.com/' },
        { arn: 'arn', created_at, id: 'dp_3' },
      ],
    });
    await expect(new WorkerRegistry().list()).resolves.toStrictEqual([
      { created: new Date(created_at), id: 'dp_1', name: 'jobs-1' },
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
