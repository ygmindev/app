import { fromBuild } from '@lib/backend/file/utils/fromBuild/fromBuild';
import { type BuildWorkflowParamsModel } from '@lib/backend/orchestrator/utils/buildWorkflow/buildWorkflow.models';
import { ENVIRONMENT } from '@lib/shared/environment/environment.constants';
import { appPrompt } from '@tool/task/core/utils/appPrompt/appPrompt';
import { NODE_BUILD } from '@tool/task/node/tasks/nodeBuild/nodeBuild.constants';
import { type NodeBuildParamsModel } from '@tool/task/node/tasks/nodeBuild/nodeBuild.models';
import { WORKER_BUILD } from '@tool/task/node/workflows/workerBuild/workerBuild.constants';
import { type WorkerBuildParamsModel } from '@tool/task/node/workflows/workerBuild/workerBuild.models';

export const workerBuild: BuildWorkflowParamsModel<
  WorkerBuildParamsModel,
  void,
  [NodeBuildParamsModel]
> = {
  context: {
    environment: ENVIRONMENT.PRODUCTION,
  },

  name: WORKER_BUILD,

  prompts: [appPrompt()],

  steps: ({ app }, context) => [
    {
      context: { ...context, app },
      name: NODE_BUILD,
      params: {
        entryFiles: { worker: 'src/worker.ts' },
        isBundleDependencies: true,
        outDirname: fromBuild(),
      },
    },
  ],
};
