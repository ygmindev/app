import { type BuildWorkflowParamsModel } from '@lib/backend/orchestrator/utils/buildWorkflow/buildWorkflow.models';
import { WORKFLOW_STEP_TYPE } from '@lib/model/orchestrator/WorkflowStep/WorkflowStep.constants';
import {
  DATASET_COLLECT_WORKFLOW,
  DATASET_JOB_NAME,
  DATASET_NAME,
  DATASET_SCHEDULE,
} from '@lib/model/quant/Dataset/Dataset.constants';

export const sofrWorkflow: BuildWorkflowParamsModel<unknown, unknown> = {
  name: DATASET_JOB_NAME[DATASET_NAME.SOFR],

  schedule: DATASET_SCHEDULE,

  steps: () => [
    {
      name: DATASET_COLLECT_WORKFLOW,
      params: { name: DATASET_NAME.SOFR },
      type: WORKFLOW_STEP_TYPE.WORKFLOW,
    },
  ],
};
