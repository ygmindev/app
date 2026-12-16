import { routes } from '@app/web-kfn/config/routes';
import { onAfterServer } from '@lib/config/node/framework/onAfterServer/onAfterServer';

export const onAfterRenderHtml = onAfterServer({ routes });
