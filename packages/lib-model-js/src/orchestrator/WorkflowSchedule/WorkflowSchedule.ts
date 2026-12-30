import { withEntity } from '@lib/backend/resource/utils/withEntity/withEntity';
import { withField } from '@lib/backend/resource/utils/withField/withField';
import { WORKFLOW_SCHEDULE_RESOURCE_NAME } from '@lib/model/orchestrator/WorkflowSchedule/WorkflowSchedule.constants';
import { type WorkflowScheduleModel } from '@lib/model/orchestrator/WorkflowSchedule/WorkflowSchedule.models';

@withEntity({ name: WORKFLOW_SCHEDULE_RESOURCE_NAME })
export class WorkflowSchedule implements WorkflowScheduleModel {
  @withField()
  cron!: string;

  @withField()
  timezone!: string;
}
