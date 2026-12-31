import { ContainerHost } from '@lib/backend/container/utils/ContainerHost/ContainerHost';
import { withTest } from '@lib/shared/test/utils/withTest/withTest';

const { displayName } = withTest({ ContainerHost });

describe(displayName, () => {
  const env = { ...process.env };
  const mockFetch = jest.fn();
  const params = {
    cpu: 1,
    environment: { A: 'b' },
    image: 'image:tag',
    memory: 2048,
    name: 'jobs',
  };

  beforeEach(() => {
    process.env.SERVER_RENDER_API_KEY = 'key';
    process.env.SERVER_RENDER_OWNER_ID = 'owner';
    mockFetch.mockReset();
    jest.spyOn(global, 'fetch').mockImplementation(mockFetch);
  });

  afterAll(() => {
    process.env = env;
    jest.restoreAllMocks();
  });

  const reply = (body: unknown, status = 200): void => {
    mockFetch.mockImplementationOnce(async () => new Response(JSON.stringify(body), { status }));
  };

  test('deploys with its variables and waits until it is live', async () => {
    reply({ deployId: 'dep', service: { id: 'srv', name: 'jobs' } }, 201);
    reply({ status: 'live' });
    await new ContainerHost().deploy(params);
    const [[request]] = mockFetch.mock.calls as [[Request]];
    expect(await request.json()).toMatchObject({
      envVars: [{ key: 'A', value: 'b' }],
      image: { imagePath: 'image:tag' },
      serviceDetails: { plan: '1c-2g', runtime: 'image' },
      type: 'background_worker',
    });
  });

  test('rejects when it cannot start', async () => {
    reply({ deployId: 'dep', service: { id: 'srv', name: 'jobs' } }, 201);
    reply({ status: 'update_failed' });
    await expect(new ContainerHost().deploy(params)).rejects.toThrow('jobs is update_failed');
  });

  test('removes only the exact name', async () => {
    reply([{ cursor: 'a', service: { id: 'other', name: 'jobs-py' } }]);
    await new ContainerHost().remove('jobs');
    expect(mockFetch).toHaveBeenCalledTimes(1);
  });
});
