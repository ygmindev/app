import { routes } from '@app/web-template/config/routes';
import { onBeforePrerender } from '@lib/config/node/framework/onBeforePrerender/onBeforePrerender';

export const onBeforePrerenderStart = onBeforePrerender({ routes });
