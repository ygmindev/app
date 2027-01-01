const mockClient = { run: jest.fn() };

jest.mock('@lib/backend/orchestrator/utils/getClient/getClient', () => ({
  getClient: async () => mockClient,
}));

import { withTest } from '@lib/shared/test/utils/withTest/withTest';
import { orchestratorClientRun } from '@tool/task/orchestrator/tasks/orchestratorClientRun/orchestratorClientRun.task';

const { displayName } = withTest({ orchestratorClientRun });

describe(displayName, () => {
  beforeEach(() => mockClient.run.mockReset().mockResolvedValue({ id: 'id' }));

  test('starts a workflow with params', async () => {
    await expect(orchestratorClientRun({ params: '{"a":1}', workflow: 'test' })).resolves.toBe(
      'id',
    );
    expect(mockClient.run).toHaveBeenCalledWith({ params: { a: 1 }, workflow: 'test' });
  });

  test('fails when the params are invalid or the workflow cannot be started', async () => {
    await expect(orchestratorClientRun({ params: '[1]', workflow: 'test' })).rejects.toThrow(
      'JSON object',
    );
    mockClient.run.mockRejectedValue(new Error('offline'));
    await expect(orchestratorClientRun({ workflow: 'test' })).rejects.toThrow('offline');
  });
});
