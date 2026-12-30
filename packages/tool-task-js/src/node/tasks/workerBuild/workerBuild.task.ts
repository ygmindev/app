import { fromBuild } from '@lib/backend/file/utils/fromBuild/fromBuild';
import { ENVIRONMENT } from '@lib/shared/environment/environment.constants';
import { appPrompt } from '@tool/task/core/utils/appPrompt/appPrompt';
import { buildTask } from '@tool/task/core/utils/buildTask/buildTask';
import { nodeBuild } from '@tool/task/node/tasks/nodeBuild/nodeBuild.task';
import { WORKER_BUILD } from '@tool/task/node/tasks/workerBuild/workerBuild.constants';
import {
  type WorkerBuildModel,
  type WorkerBuildParamsModel,
} from '@tool/task/node/tasks/workerBuild/workerBuild.models';

export const workerBuild = buildTask<WorkerBuildParamsModel, WorkerBuildModel>({
  context: {
    environment: ENVIRONMENT.PRODUCTION,
  },

  name: WORKER_BUILD,

  prompts: [appPrompt()],

  task: async (params, context) =>
    nodeBuild(
      {
        ...params,
        entryFiles: { worker: 'src/worker.ts' },
        isBundleDependencies: true,
        outDirname: fromBuild(),
      },
      context,
    ),
});
