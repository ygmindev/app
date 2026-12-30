import { appPrompt } from '@tool/task/core/utils/appPrompt/appPrompt';
import { buildTask } from '@tool/task/core/utils/buildTask/buildTask';
import { nodeDev } from '@tool/task/node/tasks/nodeDev/nodeDev.task';
import { SERVER_DEV } from '@tool/task/node/tasks/serverDev/serverDev.constants';
import {
  type ServerDevModel,
  type ServerDevParamsModel,
} from '@tool/task/node/tasks/serverDev/serverDev.models';

export const serverDev = buildTask<ServerDevParamsModel, ServerDevModel>({
  name: SERVER_DEV,

  prompts: [appPrompt()],

  task: async (params, context) => nodeDev(params, context),
});
