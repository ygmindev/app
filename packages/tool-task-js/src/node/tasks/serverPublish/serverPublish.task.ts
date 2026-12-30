import { PLATFORM } from '@lib/shared/platform/platform.constants';
import { containerPublish } from '@tool/task/container/tasks/containerPublish/containerPublish.task';
import { appPrompt } from '@tool/task/core/utils/appPrompt/appPrompt';
import { buildTask } from '@tool/task/core/utils/buildTask/buildTask';
import { serverBuild } from '@tool/task/node/tasks/serverBuild/serverBuild.task';
import { SERVER_PUBLISH } from '@tool/task/node/tasks/serverPublish/serverPublish.constants';
import {
  type ServerPublishModel,
  type ServerPublishParamsModel,
} from '@tool/task/node/tasks/serverPublish/serverPublish.models';

export const serverPublish = buildTask<ServerPublishParamsModel, ServerPublishModel>({
  name: SERVER_PUBLISH,

  prompts: [appPrompt()],

  task: async (params, context) => {
    await serverBuild({}, context);
    await containerPublish({ ...params, isBuild: true, platform: PLATFORM.NODE }, context);
  },
});
