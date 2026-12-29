import { buildTask } from '@lib/backend/orchestrator/utils/buildTask/buildTask';
import { withTest } from '@lib/shared/test/utils/withTest/withTest';

const { displayName } = withTest({ buildTask });

describe(displayName, () => {
  test('merges default params, and leaves the directory and environment of the worker alone', async () => {
    const before = { cwd: process.cwd(), env: { ...process.env } };
    const task = buildTask<{ a?: number; b?: number }, unknown>({
      params: { a: 1, b: 1 },
      task: async (params, context) => ({
        context,
        cwd: process.cwd(),
        env: { ...process.env },
        params,
      }),
    });
    const context = { overrides: { APP_NAME: 'test' }, root: '/', workflowId: 'id' };
    await expect(task({ a: 2 }, context)).resolves.toStrictEqual({
      ...before,
      context,
      params: { a: 2, b: 1 },
    });
  });
});
