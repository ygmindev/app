import { databaseConfig } from '@app/web-internal/config/database';
import { graphqlConfig } from '@app/web-internal/config/graphql';
import { routesConfig } from '@app/web-internal/config/routes';
import { onBeforeServer } from '@lib/config/node/framework/onBeforeServer/onBeforeServer';

export const onBeforeRenderHtml = onBeforeServer({
  database: () => databaseConfig.params(),
  graphql: () => graphqlConfig.params(),
  routes: routesConfig.config(),
});
