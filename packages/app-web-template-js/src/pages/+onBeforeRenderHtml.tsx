import { databaseConfig } from '@app/web-template/config/database';
import { routes } from '@app/web-template/config/routes';
import { onBeforeServer } from '@lib/config/node/framework/onBeforeServer/onBeforeServer';

export const onBeforeRenderHtml = onBeforeServer({
  database: () => databaseConfig.params(),
  routes,
});
