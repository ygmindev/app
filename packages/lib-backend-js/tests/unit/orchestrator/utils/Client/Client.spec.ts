import { Client } from '@lib/backend/orchestrator/utils/Client/Client';
import { withTest } from '@lib/shared/test/utils/withTest/withTest';

const { displayName } = withTest({ Client });

const respond = (status: number, body: unknown): Response =>
  new Response(JSON.stringify(body), { status });

const URL_BASE = 'https://test.env.us.restate.cloud:8080';

// a made-up key, in the format of Restate Cloud: `rstcloudv1_<base58>`
const createKey = (): string => {
  const alphabet = '123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz';
  const query = 'envid=env_test&region=us.restate.cloud&apikey=test';
  let value = BigInt(`0x${Buffer.from(query).toString('hex')}`);
  let encoded = '';
  while (value > 0n) {
    encoded = alphabet[Number(value % 58n)] + encoded;
    value /= 58n;
  }
  return `rstcloudv1_${encoded}`;
};

describe(displayName, () => {
  const { RESTATE_INGRESS_KEY } = process.env;
  const client = new Client();
  const mockFetch = jest.fn();

  beforeAll(async () => {
    process.env.RESTATE_INGRESS_KEY = createKey();
    jest.spyOn(globalThis, 'fetch').mockImplementation(mockFetch);
    await client.onInitialize();
  });

  beforeEach(() => {
    mockFetch.mockReset();
    mockFetch.mockImplementation(async () =>
      respond(202, { invocationId: 'inv_1', status: 'Accepted' }),
    );
  });

  afterAll(() => {
    jest.restoreAllMocks();
    Reflect.deleteProperty(process.env, 'RESTATE_INGRESS_KEY');
    RESTATE_INGRESS_KEY && (process.env.RESTATE_INGRESS_KEY = RESTATE_INGRESS_KEY);
  });

  test('starts a workflow, and returns an id usable as a database id', async () => {
    const { id } = await client.run({
      context: { app: 'app' },
      params: { a: 1 },
      workflow: 'test',
    });
    expect(id).toMatch(/^[\da-f]{24}$/);
    const [[url, { body }]] = mockFetch.mock.calls;
    expect(String(url)).toBe(`${URL_BASE}/test/${id}/run/send`);
    expect(JSON.parse(new TextDecoder().decode(body))).toStrictEqual({
      context: { app: 'app' },
      params: { a: 1 },
    });
  });

  test('starts a workflow with the id of a saved job', async () => {
    await expect(client.run({ id: 'job', workflow: 'test' })).resolves.toStrictEqual({ id: 'job' });
    expect(String(mockFetch.mock.calls[0][0])).toBe(`${URL_BASE}/test/job/run/send`);
  });

  test('requests a workflow to stop', async () => {
    await expect(client.stop({ id: 'id', workflow: 'test' })).resolves.toBeUndefined();
    expect(String(mockFetch.mock.calls[0][0])).toBe(`${URL_BASE}/test/id/stop/send`);
  });

  test('ignores a workflow that is not deployed, but not other errors', async () => {
    mockFetch.mockResolvedValueOnce(respond(404, { message: 'not found' }));
    await expect(client.stop({ id: 'id', workflow: 'test' })).resolves.toBeUndefined();
    mockFetch.mockResolvedValueOnce(respond(401, { message: 'unauthorized' }));
    await expect(client.stop({ id: 'id', workflow: 'test' })).rejects.toThrow('401');
  });
});
