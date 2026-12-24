import { type DatabaseConfigModel } from '@lib/config/database/database.models';

export type CreateTestDatabaseModel = {
  params(): DatabaseConfigModel;
  stop(): Promise<void>;
};
