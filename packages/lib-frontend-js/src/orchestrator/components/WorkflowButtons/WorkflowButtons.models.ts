import { type WorkflowTitlePropsModel } from '@lib/frontend/orchestrator/components/WorkflowTitle/WorkflowTitle.models';
import { type JobModel } from '@lib/model/orchestrator/Job/Job.models';

export type WorkflowButtonsPropsModel = Pick<WorkflowTitlePropsModel, 'status' | 'workflow'> & {
  /** job stopped by the stop button */
  jobId?: string;

  onWorkflowStart?(params: Partial<JobModel>): void;
};

export type WorkflowButtonsRefModel = {
  start(params?: { params?: unknown }): Promise<void>;
  stop(jobId: string): Promise<void>;
};
