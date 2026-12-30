import { withEntity } from '@lib/backend/resource/utils/withEntity/withEntity';
import { withField } from '@lib/backend/resource/utils/withField/withField';
import { ExecutionContext } from '@lib/model/orchestrator/ExecutionContext/ExecutionContext';
import { type ExecutionContextModel } from '@lib/model/orchestrator/ExecutionContext/ExecutionContext.models';
import { type JOB_STATUS } from '@lib/model/orchestrator/Job/Job.constants';
import { Prompt } from '@lib/model/orchestrator/Prompt/Prompt';
import { type PromptArrayModel } from '@lib/model/orchestrator/Prompt/Prompt.models';
import {
  WORKFLOW_EXECUTION,
  WORKFLOW_RESOURCE_NAME,
} from '@lib/model/orchestrator/Workflow/Workflow.constants';
import { type WorkflowModel } from '@lib/model/orchestrator/Workflow/Workflow.models';
import { WorkflowSchedule } from '@lib/model/orchestrator/WorkflowSchedule/WorkflowSchedule';
import { type WorkflowScheduleModel } from '@lib/model/orchestrator/WorkflowSchedule/WorkflowSchedule.models';
import { WorkflowStep } from '@lib/model/orchestrator/WorkflowStep/WorkflowStep';
import { type WorkflowStepModel } from '@lib/model/orchestrator/WorkflowStep/WorkflowStep.models';
import { Resource } from '@lib/model/resource/Resource/Resource';
import { DATA_TYPE } from '@lib/shared/data/data.constants';

@withEntity({ name: WORKFLOW_RESOURCE_NAME })
export class Workflow<TParams = unknown, TResult = unknown>
  extends Resource()
  implements WorkflowModel<TParams, TResult>
{
  @withField({ isOptional: true, Resource: () => ExecutionContext })
  context?: ExecutionContextModel;

  @withField({ isOptional: true })
  description?: string;

  @withField({ isOptional: true })
  execution?: WORKFLOW_EXECUTION;

  @withField({ isOptional: true, type: DATA_TYPE.NUMBER })
  interval?: number;

  @withField({ isOptional: true, type: DATA_TYPE.DATE })
  lastRunAt?: Date;

  @withField({ isOptional: true })
  lastRunStatus?: JOB_STATUS;

  @withField()
  name!: string;

  @withField({ isOptional: true, type: DATA_TYPE.JSON })
  params?: TParams;

  @withField({ isArray: true, isOptional: true, Resource: () => Prompt })
  prompts?: PromptArrayModel<TParams>;

  @withField({ isOptional: true, type: DATA_TYPE.NUMBER })
  retry?: number;

  @withField({ isOptional: true, Resource: () => WorkflowSchedule })
  schedule?: WorkflowScheduleModel;

  @withField({ isArray: true, isOptional: true, Resource: () => WorkflowStep })
  steps?: Array<WorkflowStepModel>;

  @withField({ isOptional: true, type: DATA_TYPE.NUMBER })
  timeout?: number;
}
