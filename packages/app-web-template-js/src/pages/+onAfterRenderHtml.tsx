import { routes } from '@app/web-template/config/routes';
import { onAfterServer } from '@lib/config/node/framework/onAfterServer/onAfterServer';

export const onAfterRenderHtml = onAfterServer({ routes });
