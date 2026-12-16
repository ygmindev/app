import { routesConfig } from '@app/web-ai/config/routes';
import { onAfterServer } from '@lib/config/node/framework/onAfterServer/onAfterServer';

export const onAfterRenderHtml = onAfterServer({ routes: routesConfig.config() });
