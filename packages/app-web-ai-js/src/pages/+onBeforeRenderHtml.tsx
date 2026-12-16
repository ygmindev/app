import { databaseConfig } from '@app/web-ai/config/database';
import { graphqlConfig } from '@app/web-ai/config/graphql';
import { routesConfig } from '@app/web-ai/config/routes';
import { onBeforeServer } from '@lib/config/node/framework/onBeforeServer/onBeforeServer';

export const onBeforeRenderHtml = onBeforeServer({
  database: () => databaseConfig.params(),
  graphql: () => graphqlConfig.params(),
  routes: routesConfig.config(),
});
