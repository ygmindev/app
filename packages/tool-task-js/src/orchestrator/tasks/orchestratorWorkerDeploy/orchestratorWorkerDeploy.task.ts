import { ContainerHost } from '@lib/backend/container/utils/ContainerHost/ContainerHost';
import { getClient } from '@lib/backend/orchestrator/utils/getClient/getClient';
import { WorkerRegistry } from '@lib/backend/orchestrator/utils/WorkerRegistry/WorkerRegistry';
import { orchestratorConfig } from '@lib/config/orchestrator/orchestrator';
import { InvalidArgumentError } from '@lib/shared/core/errors/InvalidArgumentError/InvalidArgumentError';
import { EnvironmentVariableError } from '@lib/shared/environment/errors/EnvironmentVariableError/EnvironmentVariableError';
import { logger } from '@lib/shared/logging/utils/Logger/Logger';
import { buildTask } from '@tool/task/core/utils/buildTask/buildTask';
import { ORCHESTRATOR_WORKER_DEPLOY } from '@tool/task/orchestrator/tasks/orchestratorWorkerDeploy/orchestratorWorkerDeploy.constants';
import { type OrchestratorWorkerDeployParamsModel } from '@tool/task/orchestrator/tasks/orchestratorWorkerDeploy/orchestratorWorkerDeploy.models';
import { WORKER_VERSION } from '@tool/task/orchestrator/utils/staleWorkers/staleWorkers';

export const orchestratorWorkerDeploy = buildTask<OrchestratorWorkerDeployParamsModel, object>({
  description:
    'Start a new version of each worker, register it with the orchestrator, then sync the schedules. ' +
    'Passes the variables listed in orchestratorConfig.workers.environment to the workers.',

  name: ORCHESTRATOR_WORKER_DEPLOY,

  prompts: [{ key: 'imagePrefix' }, { key: 'imageTag' }, { key: 'version' }],

  task: async ({ imagePrefix, imageTag, version }) => {
    if (!imagePrefix || !imageTag) {
      throw new InvalidArgumentError('imagePrefix and imageTag are required');
    }
    if (!WORKER_VERSION.test(version)) throw new InvalidArgumentError(`version ${version}`);

    const { environment: variables, workers } = orchestratorConfig.params().workers;
    const environment = Object.fromEntries(
      variables.map((variable) => {
        const value = process.env[variable];
        if (!value) throw new EnvironmentVariableError(variable);
        return [variable, value];
      }),
    );

    const host = new ContainerHost();
    const registry = new WorkerRegistry();
    if (!process.env.RESTATE_INGRESS_KEY) {
      throw new EnvironmentVariableError('RESTATE_INGRESS_KEY');
    }

    await Promise.all(
      workers.map(async ({ cpu, image, memory, name, platform }) =>
        host.deploy({
          cpu,
          environment: {
            ...environment,
            ENV_PLATFORM: platform,
            NODE_ENV: 'production',
            RESTATE_CONNECT_NAME: `${name}-${version}`,
          },
          image: `${imagePrefix}/${image}:${imageTag}`,
          memory,
          name: `${name}-${version}`,
        }),
      ),
    );

    for (const { name } of workers) {
      await registry.register(`${name}-${version}`);
      logger.info(`registered ${name}-${version}`);
    }

    const client = await getClient();
    for (const { name, schedule } of orchestratorConfig.params().workflows) {
      schedule && (await client.schedule({ workflow: name }));
    }
    return {};
  },
});
