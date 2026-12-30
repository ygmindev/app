import { ENVIRONMENT } from '@lib/shared/environment/environment.constants';
import { buildTask } from '@tool/task/core/utils/buildTask/buildTask';
import { nodeBuild } from '@tool/task/node/tasks/nodeBuild/nodeBuild.task';
import { SERVER_BUILD } from '@tool/task/node/tasks/serverBuild/serverBuild.constants';
import {
  type ServerBuildModel,
  type ServerBuildParamsModel,
} from '@tool/task/node/tasks/serverBuild/serverBuild.models';

export const serverBuild = buildTask<ServerBuildParamsModel, ServerBuildModel>({
  context: {
    environment: ENVIRONMENT.PRODUCTION,
  },

  name: SERVER_BUILD,

  task: async ({ entryFiles = 'src/index.ts', ...params }, context) =>
    nodeBuild({ ...params, entryFiles }, context),
});
