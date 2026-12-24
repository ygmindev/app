import { type _CreateTestDatabaseModel } from '@lib/backend/test/utils/createTestDatabase/_createTestDatabase.models';
import { MongoMemoryServer } from 'mongodb-memory-server';

export const _createTestDatabase = async (): Promise<_CreateTestDatabaseModel> => {
  const server = await MongoMemoryServer.create();
  return {
    host: server.getUri(),
    stop: async () => {
      await server.stop();
    },
  };
};
