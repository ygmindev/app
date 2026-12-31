import { ContainerHost } from '@lib/backend/container/utils/ContainerHost/ContainerHost';
import { WorkerRegistry } from '@lib/backend/orchestrator/utils/WorkerRegistry/WorkerRegistry';
import { workerConfig } from '@lib/config/worker/worker';
import { logger } from '@lib/shared/logging/utils/Logger/Logger';
import { buildTask } from '@tool/task/core/utils/buildTask/buildTask';
import { WORKERS_CLEAN_UP } from '@tool/task/worker/tasks/workersCleanUp/workersCleanUp.constants';
import { staleWorkers } from '@tool/task/worker/utils/staleWorkers/staleWorkers';

export const workersCleanUp = buildTask<object, object>({
  description:
    'Remove worker versions that were replaced and have finished their runs. Do not run it during a deploy.',

  name: WORKERS_CLEAN_UP,

  task: async () => {
    const host = new ContainerHost();
    const registry = new WorkerRegistry();
    const { replaced, unregistered } = staleWorkers({
      hosted: await host.list(),
      names: workerConfig.params().workers.map(({ name }) => name),
      registered: await registry.list(),
    });
    for (const { id, name } of replaced) {
      if (await registry.isDrained(id)) {
        await registry.remove(id);
        await host.remove(name);
        logger.info(`removed ${name}`);
      } else {
        logger.info(`kept ${name}: it still has runs in progress`);
      }
    }
    for (const name of unregistered) {
      await host.remove(name);
      logger.info(`removed ${name}: it is not registered`);
    }
    return {};
  },
});
