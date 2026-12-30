import { type BuildWorkflowParamsModel } from '@lib/backend/orchestrator/utils/buildWorkflow/buildWorkflow.models';
import { WORKFLOW_STEP_TYPE } from '@lib/model/orchestrator/WorkflowStep/WorkflowStep.constants';
import {
  DATASET_COLLECT_WORKFLOW,
  DATASET_JOB_NAME,
} from '@lib/model/quant/Dataset/Dataset.constants';

export const marketDataWorkflow: BuildWorkflowParamsModel<unknown, unknown> = {
  name: DATASET_JOB_NAME,

  schedule: { cron: '10 12 * * 1-5', timezone: 'America/New_York' },

  steps: () => [{ name: DATASET_COLLECT_WORKFLOW, type: WORKFLOW_STEP_TYPE.WORKFLOW }],
};
