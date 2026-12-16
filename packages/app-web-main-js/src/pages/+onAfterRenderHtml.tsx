import { routesConfig } from '@app/web-main/config/routes';
import { onAfterServer } from '@lib/config/node/framework/onAfterServer/onAfterServer';

export const onAfterRenderHtml = onAfterServer({ routes: routesConfig.config() });
