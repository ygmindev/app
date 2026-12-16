import { DATABASE_TYPE } from '@lib/backend/database/database.constants';
import { Database } from '@lib/backend/database/utils/Database/Database';
import { type ServerlessRequestContextModel } from '@lib/backend/serverless/serverless.models';
import { createLambdaHandler } from '@lib/backend/serverless/utils/createLambdaHandler/createLambdaHandler';
import {
  LAMBDA_PLUGIN,
  LAMBDA_TYPE,
} from '@lib/backend/serverless/utils/createLambdaHandler/createLambdaHandler.constants';
import { databaseConfig } from '@lib/config/database/database.base';
import { Container } from '@lib/shared/core/utils/Container/Container';
import { initialize } from '@service/lambda/setup/utils/initialize/initialize';

const context: ServerlessRequestContextModel = {};

export const main = createLambdaHandler({
  context,
  // graphql: graphqlConfig.params(),
  // onClose: cleanup,
  onInitialize: async () => {
    if (!context.database) {
      await initialize({ database: () => databaseConfig.params() });
      context.database = Container.get(Database, DATABASE_TYPE.MONGO);
    }
  },
  plugins: [LAMBDA_PLUGIN.AUTHENTICATION],
  type: LAMBDA_TYPE.GRAPHQL,
});
