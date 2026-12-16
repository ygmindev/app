import { databaseConfig } from '@app/web-kfn/config/database';
import { graphqlConfig } from '@app/web-kfn/config/graphql';
import { routes } from '@app/web-kfn/config/routes';
import { onBeforeServer } from '@lib/config/node/framework/onBeforeServer/onBeforeServer';

export const onBeforeRenderHtml = onBeforeServer({
  database: () => databaseConfig.params(),
  graphql: () => graphqlConfig.params(),
  routes,
});
