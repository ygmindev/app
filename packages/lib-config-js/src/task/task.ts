import { type TaskConfigModel } from '@lib/config/task/task.models';
import { Config } from '@lib/config/utils/Config/Config';

/** how the CLI finds the tasks and workflows of `@tool/task` */
export const taskConfig = new Config<TaskConfigModel>({
  params: () => ({
    taskExtension: '.task.ts',

    workflowExtension: '.workflow.ts',
  }),
});
