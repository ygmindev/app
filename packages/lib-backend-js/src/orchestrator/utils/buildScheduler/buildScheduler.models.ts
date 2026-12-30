import { type WorkflowScheduleModel } from '@lib/model/orchestrator/WorkflowSchedule/WorkflowSchedule.models';

export type ScheduleModel = WorkflowScheduleModel & {
  workflow: string;
};

export type BuildSchedulerParamsModel = {
  schedules: Array<ScheduleModel>;

  createJob(workflow: string): Promise<string>;
};
