import { LocalStorage } from '@lib/backend/core/utils/LocalStorage/LocalStorage';
import { loggingConfig as configBase } from '@lib/config/node/logging/logging.base';
import { Container } from '@lib/shared/core/utils/Container/Container';

export const loggingConfig = configBase.extend(() => ({
  context: () => ({ ns: Container.get(LocalStorage).get('ns') }),

  onLog: (log) => Container.get(LocalStorage).get('onLog')?.(log),
}));
