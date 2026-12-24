import { _createTestDatabase } from '@lib/backend/test/utils/createTestDatabase/_createTestDatabase';
import { type CreateTestDatabaseModel } from '@lib/backend/test/utils/createTestDatabase/createTestDatabase.models';
import { databaseConfig } from '@lib/config/database/database.test';

// Starts an empty, in-memory database that is discarded on `stop`
export const createTestDatabase = async (): Promise<CreateTestDatabaseModel> => {
  const { host, stop } = await _createTestDatabase();
  return {
    params: () => ({
      ...databaseConfig.params(),
      database: 'test',
      host,
      password: undefined,
      username: undefined,
    }),
    stop,
  };
};
