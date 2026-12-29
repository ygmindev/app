import {
  type PingTaskModel,
  type PingTaskParamsModel,
} from '@lib/backend/dev/tasks/pingTask/pingTask.models';
import { buildTask } from '@lib/backend/orchestrator/utils/buildTask/buildTask';
import { sleep } from '@lib/shared/core/utils/sleep/sleep';
import { logger } from '@lib/shared/logging/utils/Logger/Logger';

export const pingTask = buildTask<PingTaskParamsModel, PingTaskModel>({
  task: async ({ test }, _context, signal) => {
    await sleep(5000);
    signal?.throwIfAborted();
    logger.info(`@@@ pingTask: ${test}`);
    return { message: 'success' };
  },
});
