import { withDatabaseEntity } from '@lib/backend/resource/utils/withDatabaseEntity/withDatabaseEntity';
import { withDatabaseField } from '@lib/backend/resource/utils/withDatabaseField/withDatabaseField';
import {
  JOB_RUN_RESOURCE_NAME,
  type JOB_RUN_STATUS,
} from '@lib/model/orchestrator/JobRun/JobRun.constants';
import { type JobRunModel } from '@lib/model/orchestrator/JobRun/JobRun.models';
import { EntityResource } from '@lib/model/resource/EntityResource/EntityResource';
import { DATA_TYPE } from '@lib/shared/data/data.constants';

@withDatabaseEntity({
  indices: [{ keys: ['name', 'started_at'] }],
  name: JOB_RUN_RESOURCE_NAME,
})
export class JobRun extends EntityResource implements JobRunModel {
  @withDatabaseField({ isOptional: true })
  detail?: string;

  @withDatabaseField({ isOptional: true, type: DATA_TYPE.NUMBER })
  duration_ms?: number;

  @withDatabaseField({ isOptional: true, type: DATA_TYPE.DATE })
  finished_at?: Date;

  @withDatabaseField()
  name!: string;

  @withDatabaseField({ isOptional: true })
  run_url?: string;

  @withDatabaseField({ type: DATA_TYPE.DATE })
  started_at!: Date;

  @withDatabaseField()
  status!: JOB_RUN_STATUS;

  @withDatabaseField({ isOptional: true })
  trigger?: string;
}
