import { {{NAME}}(constantCase) } from '@lib/backend/{{MODULE}}(camelCase)/workflows/{{NAME}}(camelCase)/{{NAME}}(camelCase).constants';
import { type {{NAME}}(pascalCase)ParamsModel, type {{NAME}}(pascalCase)Model } from '@lib/backend/{{MODULE}}(camelCase)/workflows/{{NAME}}(camelCase)/{{NAME}}(camelCase).models';
import { type BuildWorkflowParamsModel } from '@lib/backend/orchestrator/utils/buildWorkflow/buildWorkflow.models';

export const {{NAME}}(camelCase): BuildWorkflowParamsModel<
  {{NAME}}(pascalCase)ParamsModel,
  {{NAME}}(pascalCase)Model,
  [{{NAME}}(pascalCase)ParamsModel]
> = {
  name: {{NAME}}(constantCase),

  // each step names a task or workflow registered in `orchestratorConfig`
  steps: (params) => [{ name: 'TODO', params }],
};
