import { DATABASE_TYPE } from '@lib/backend/database/database.constants';
import { Database } from '@lib/backend/database/utils/Database/Database';
import { withJobLogs } from '@lib/backend/orchestrator/utils/withJobLogs/withJobLogs';
import { createTestDatabase } from '@lib/backend/test/utils/createTestDatabase/createTestDatabase';
import { type CreateTestDatabaseModel } from '@lib/backend/test/utils/createTestDatabase/createTestDatabase.models';
import { type LogMessageModel } from '@lib/model/logging/LogMessage/LogMessage.models';
import { JOB_RESOURCE_NAME, JOB_TYPE } from '@lib/model/orchestrator/Job/Job.constants';
import { Job } from '@lib/model/orchestrator/Job/Job.entity';
import { type JobModel } from '@lib/model/orchestrator/Job/Job.models';
import { Container } from '@lib/shared/core/utils/Container/Container';
import { PubSub } from '@lib/shared/core/utils/PubSub/PubSub';
import { logger } from '@lib/shared/logging/utils/Logger/Logger';
import { withTest } from '@lib/shared/test/utils/withTest/withTest';
import toString from 'lodash/toString';

const { displayName } = withTest({ withJobLogs });

describe(displayName, () => {
  const isConnected = jest.fn();
  const publish = jest.fn();
  let database: Database;
  let testDatabase: CreateTestDatabaseModel;
  let id: string;

  const getLogs = async (): Promise<Array<Partial<LogMessageModel>>> =>
    (await database.getRepository<JobModel>({ name: JOB_RESOURCE_NAME }).get({ id })).result
      ?.logs ?? [];

  beforeAll(async () => {
    testDatabase = await createTestDatabase();
    database = new Database({ ...testDatabase.params(), entities: [Job] });
    await database.initialize();
    Container.set(Database, database, DATABASE_TYPE.MONGO);
    Container.set(PubSub, { isConnected, publish } as unknown as PubSub);
  });

  afterAll(async () => {
    await database.cleanUp();
    await testDatabase.stop();
  });

  beforeEach(async () => {
    publish.mockReset();
    isConnected.mockReturnValue(true);
    const { result } = await database
      .getRepository<JobModel>({ name: JOB_RESOURCE_NAME })
      .create({ form: { name: 'test', type: JOB_TYPE.WORKFLOW } });
    id = toString(result?._id);
  });

  test('saves the logs of a task to its job', async () => {
    const task = withJobLogs(async () => {
      logger.info({ process: 'p', type: 't' }, 'hello');
      logger.warn('careful');
    });
    await task({}, { workflowId: id });
    expect(await getLogs()).toEqual([
      expect.objectContaining({ message: 'hello', process: 'p', type: 't' }),
      expect.objectContaining({ message: 'careful' }),
    ]);
  });

  test('keeps the logs of all tasks that end at the same time', async () => {
    const messages = Array.from({ length: 20 }, (_, i) => `task ${i}`);
    await Promise.all(
      messages.map(async (v) =>
        withJobLogs(async () => {
          logger.info(v);
        })({}, { workflowId: id }),
      ),
    );
    expect((await getLogs()).map((v) => v.message).sort()).toEqual([...messages].sort());
  });

  test('publishes each log live, unless there is no connection', async () => {
    const task = withJobLogs(async () => logger.info('hello'));
    await task({}, { workflowId: id });
    expect(publish).toHaveBeenCalledTimes(1);
    expect(publish).toHaveBeenCalledWith(
      'LogMessage',
      expect.objectContaining({ message: 'hello' }),
      [id],
    );
    isConnected.mockReturnValue(false);
    await task({}, { workflowId: id });
    expect(publish).toHaveBeenCalledTimes(1);
    expect(await getLogs()).toHaveLength(2);
  });

  test('saves nothing when there is no workflowId or no logs', async () => {
    await withJobLogs(async () => {})({}, { workflowId: id });
    await withJobLogs(async () => {
      logger.info('no job');
    })({});
    expect(await getLogs()).toEqual([]);
  });
});
