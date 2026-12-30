import { type ExecutionContextModel } from '@lib/model/orchestrator/ExecutionContext/ExecutionContext.models';
import { type JOB_STATUS } from '@lib/model/orchestrator/Job/Job.constants';
import { type PromptArrayModel } from '@lib/model/orchestrator/Prompt/Prompt.models';
import { type WORKFLOW_EXECUTION } from '@lib/model/orchestrator/Workflow/Workflow.constants';
import { type WorkflowScheduleModel } from '@lib/model/orchestrator/WorkflowSchedule/WorkflowSchedule.models';
import { type WorkflowStepModel } from '@lib/model/orchestrator/WorkflowStep/WorkflowStep.models';
import { type ResourceModel } from '@lib/model/resource/Resource/Resource.models';

export type WorkflowModel<TParams = unknown, TResult = unknown> = ResourceModel & {
  context?: ExecutionContextModel;

  description?: string;

  execution?: WORKFLOW_EXECUTION;

  interval?: number;

  lastRunAt?: Date;

  lastRunStatus?: JOB_STATUS;

  name: string;

  params?: TParams;

  prompts?: PromptArrayModel<TParams>;

  retry?: number;

  schedule?: WorkflowScheduleModel;

  steps?: Array<WorkflowStepModel>;

  timeout?: number;
};
