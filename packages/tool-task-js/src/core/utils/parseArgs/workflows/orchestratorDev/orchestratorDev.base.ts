import { type BuildWorkflowParamsModel } from '@tool/task/orchestrator/utils/buildWorkflow/buildWorkflow.models';

export const orchestratorDev: BuildWorkflowParamsModel = {
  name: 'orchestratorDev',

  steps: () => [
    // ['orchestratorRun'], ['orchestratorBuild']
  ],
};
