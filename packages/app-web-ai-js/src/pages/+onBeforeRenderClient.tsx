import { routesConfig } from '@app/web-ai/config/routes';
import { onBeforeClient } from '@lib/config/node/framework/onBeforeClient/onBeforeClient';

export const onBeforeRenderClient = onBeforeClient({ routes: routesConfig.config() });
