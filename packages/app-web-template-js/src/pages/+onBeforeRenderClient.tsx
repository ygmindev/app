import { routes } from '@app/web-template/config/routes';
import { onBeforeClient } from '@lib/config/node/framework/onBeforeClient/onBeforeClient';

export const onBeforeRenderClient = onBeforeClient({ routes });
