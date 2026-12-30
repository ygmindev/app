import { type LogMessageModel } from '@lib/model/logging/LogMessage/LogMessage.models';
import { type JOB_STATUS } from '@lib/model/orchestrator/Job/Job.constants';
import { type EntityResourceModel } from '@lib/model/resource/EntityResource/EntityResource.models';

export type JobModel<TParams extends unknown = unknown> = EntityResourceModel & {
  /** reason of a failure */
  error?: string;

  logs?: Array<Partial<LogMessageModel>>;

  params?: TParams;

  status?: JOB_STATUS;

  workflowName: string;
};
