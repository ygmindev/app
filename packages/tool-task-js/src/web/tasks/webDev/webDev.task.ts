import { executeParallel } from '@tool/task/core/tasks/executeParallel/executeParallel.task';
import { appNamePrompt } from '@tool/task/core/utils/appNamePrompt/appNamePrompt';
import { buildTask } from '@tool/task/core/utils/buildTask/buildTask';
import { WEB_DEV } from '@tool/task/web/tasks/webDev/webDev.constants';
import {
  type WebDevModel,
  type WebDevParamsModel,
} from '@tool/task/web/tasks/webDev/webDev.models';

export const webDev = buildTask<WebDevParamsModel, WebDevModel>({
  name: WEB_DEV,

  prompts: [appNamePrompt({ prefix: '@app/web' })],

  task: async ({ name }, context) =>
    executeParallel(
      {
        commands: [
          `run serverDev --app=@service/${name} --pathname=src/index.ts`,
          `run serverDev --app=@app/web-${name} --pathname=src/index.ts`,
        ],
      },
      context,
    ),
});
