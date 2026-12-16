import { databaseConfig } from '@app/web-kfn/config/database';
import { routes } from '@app/web-kfn/config/routes';
import { onBeforePrerender } from '@lib/config/node/framework/onBeforePrerender/onBeforePrerender';

export const onBeforePrerenderStart = onBeforePrerender({
  database: () => databaseConfig.params(),
  routes,
});
