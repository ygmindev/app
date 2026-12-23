import { type JOB_RUN_STATUS } from '@lib/model/orchestrator/JobRun/JobRun.constants';
import { type EntityResourceModel } from '@lib/model/resource/EntityResource/EntityResource.models';

export type JobRunModel = EntityResourceModel & {
  detail?: string;

  duration_ms?: number;

  finished_at?: Date;

  name: string;

  run_url?: string;

  started_at: Date;

  status: JOB_RUN_STATUS;

  trigger?: string;
};
