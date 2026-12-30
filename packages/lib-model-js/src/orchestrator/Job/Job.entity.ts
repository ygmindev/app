import { withDatabaseEntity } from '@lib/backend/resource/utils/withDatabaseEntity/withDatabaseEntity';
import { withDatabaseField } from '@lib/backend/resource/utils/withDatabaseField/withDatabaseField';
import { type LogMessageModel } from '@lib/model/logging/LogMessage/LogMessage.models';
import {
  JOB_RESOURCE_NAME,
  type JOB_STATUS,
  type JOB_TYPE,
} from '@lib/model/orchestrator/Job/Job.constants';
import { type JobModel } from '@lib/model/orchestrator/Job/Job.models';
import { EntityResource } from '@lib/model/resource/EntityResource/EntityResource';
import { DATA_TYPE } from '@lib/shared/data/data.constants';

@withDatabaseEntity({
  indices: [{ keys: ['type', 'name', 'created'] }],
  name: JOB_RESOURCE_NAME,
})
export class Job<TParams extends unknown = unknown>
  extends EntityResource
  implements JobModel<TParams>
{
  @withDatabaseField({ isOptional: true })
  error?: string;

  @withDatabaseField({ isOptional: true, type: DATA_TYPE.JSON })
  logs?: Array<Partial<LogMessageModel>>;

  @withDatabaseField()
  name!: string;

  @withDatabaseField({ isOptional: true, type: DATA_TYPE.JSON })
  params?: TParams;

  @withDatabaseField({ isOptional: true })
  status?: JOB_STATUS;

  @withDatabaseField()
  type!: JOB_TYPE;
}
