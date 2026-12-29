import { orchestratorConfig } from '@lib/config/orchestrator/orchestrator';
import { type GetWorkflowsModel } from '@lib/config/orchestrator/utils/getWorkflows/getWorkflows.models';
import uniqBy from 'lodash/uniqBy';

/** workflows of every pipeline: one that is in several pipelines is returned once */
export const getWorkflows = (): GetWorkflowsModel =>
  uniqBy(
    orchestratorConfig.params().pipelines.flatMap(({ workflows }) => workflows),
    'name',
  );
