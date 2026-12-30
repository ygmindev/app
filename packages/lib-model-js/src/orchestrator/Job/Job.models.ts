import { type LogMessageModel } from '@lib/model/logging/LogMessage/LogMessage.models';
import { type JOB_STATUS, type JOB_TYPE } from '@lib/model/orchestrator/Job/Job.constants';
import { type EntityResourceModel } from '@lib/model/resource/EntityResource/EntityResource.models';

export type JobModel<TParams extends unknown = unknown> = EntityResourceModel & {
  error?: string;

  logs?: Array<Partial<LogMessageModel>>;

  name: string;

  params?: TParams;

  status?: JOB_STATUS;

  type: JOB_TYPE;
};
