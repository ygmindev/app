import { withJobLogs } from '@lib/backend/orchestrator/utils/withJobLogs/withJobLogs';
import { Container } from '@lib/shared/core/utils/Container/Container';
import { PubSub } from '@lib/shared/core/utils/PubSub/PubSub';
import { logger } from '@lib/shared/logging/utils/Logger/Logger';
import { withTest } from '@lib/shared/test/utils/withTest/withTest';

const { displayName } = withTest({ withJobLogs });

describe(displayName, () => {
  const publish = jest.fn();
  const isConnected = jest.fn(() => true);
  const task = withJobLogs(async (params) => {
    logger.info(`hello ${params as string}`);
    logger.info({ process: 'id', secret: 1, type: 'success' }, 'done');
  });

  beforeEach(() => {
    publish.mockReset();
    Container.set(PubSub, { isConnected, publish } as unknown as PubSub);
  });

  test('publishes the logs of a task under the id of its job', async () => {
    await task('a', { workflowId: 'id' });
    logger.info('outside');
    expect(publish.mock.calls).toStrictEqual([
      ['LogMessage', expect.objectContaining({ level: 30, message: 'hello a' }), ['id']],
      [
        'LogMessage',
        {
          _id: expect.any(String),
          created: expect.any(Date),
          level: 30,
          message: 'done',
          process: 'id',
          type: 'success',
        },
        ['id'],
      ],
    ]);
  });

  test('does not publish an error of publishing', async () => {
    publish.mockImplementation(async () => logger.error('failed to publish'));
    await task('a', { workflowId: 'id' });
    expect(publish).toHaveBeenCalledTimes(2);
  });

  test('skips publishing when there is no connection', async () => {
    isConnected.mockReturnValueOnce(false).mockReturnValueOnce(false);
    await task('a', { workflowId: 'id' });
    expect(publish).not.toHaveBeenCalled();
  });
});
