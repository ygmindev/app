import { getClient } from '@lib/backend/orchestrator/utils/getClient/getClient';
import { InvalidArgumentError } from '@lib/shared/core/errors/InvalidArgumentError/InvalidArgumentError';
import { logger } from '@lib/shared/logging/utils/Logger/Logger';
import {
  type ClientRunModel,
  type ClientRunParamsModel,
} from '@tool/task/core/tasks/clientRun/clientRun.models';
import { buildTask } from '@tool/task/core/utils/buildTask/buildTask';
import isPlainObject from 'lodash/isPlainObject';

const parseParams = (params: string): Record<string, unknown> => {
  try {
    const value = JSON.parse(params) as Record<string, unknown>;
    if (isPlainObject(value)) return value;
  } catch {}
  throw new InvalidArgumentError(`--params has to be a JSON object: ${params}`);
};

export const clientRun = buildTask<ClientRunParamsModel, ClientRunModel>({
  prompts: [{ key: 'workflow' }],

  task: async ({ params, workflow }) => {
    const paramsF = params ? parseParams(params) : {};
    const client = await getClient();
    const { id } = await client.run({ params: paramsF, workflow });
    logger.success(`started ${workflow}: ${id}`);
    return id;
  },
});
