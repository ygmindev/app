import { getClient } from '@lib/backend/orchestrator/utils/getClient/getClient';
import { InvalidArgumentError } from '@lib/shared/core/errors/InvalidArgumentError/InvalidArgumentError';
import { logger } from '@lib/shared/logging/utils/Logger/Logger';
import { buildTask } from '@tool/task/core/utils/buildTask/buildTask';
import { ORCHESTRATOR_CLIENT_RUN } from '@tool/task/orchestrator/tasks/orchestratorClientRun/orchestratorClientRun.constants';
import {
  type OrchestratorClientRunModel,
  type OrchestratorClientRunParamsModel,
} from '@tool/task/orchestrator/tasks/orchestratorClientRun/orchestratorClientRun.models';
import isPlainObject from 'lodash/isPlainObject';

const parseParams = (params: string): Record<string, unknown> => {
  try {
    const value = JSON.parse(params) as Record<string, unknown>;
    if (isPlainObject(value)) return value;
  } catch {}
  throw new InvalidArgumentError(`--params has to be a JSON object: ${params}`);
};

export const orchestratorClientRun = buildTask<
  OrchestratorClientRunParamsModel,
  OrchestratorClientRunModel
>({
  name: ORCHESTRATOR_CLIENT_RUN,

  prompts: [{ key: 'workflow' }],

  task: async ({ params, workflow }) => {
    const paramsF = params ? parseParams(params) : {};
    const client = await getClient();
    const { id } = await client.run({ params: paramsF, workflow });
    logger.success(`started ${workflow}: ${id}`);
    return id;
  },
});
