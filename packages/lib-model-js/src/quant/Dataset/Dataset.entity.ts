import { withDatabaseEntity } from '@lib/backend/resource/utils/withDatabaseEntity/withDatabaseEntity';
import { withDatabaseField } from '@lib/backend/resource/utils/withDatabaseField/withDatabaseField';
import {
  DATASET_RESOURCE_NAME,
  type DATASET_RUN_STATUS,
} from '@lib/model/quant/Dataset/Dataset.constants';
import { type DatasetModel } from '@lib/model/quant/Dataset/Dataset.models';
import { EntityResource } from '@lib/model/resource/EntityResource/EntityResource';
import { DATA_TYPE } from '@lib/shared/data/data.constants';

@withDatabaseEntity({
  indices: [{ isUnique: true, keys: ['domain'] }],
  name: DATASET_RESOURCE_NAME,
})
export class Dataset extends EntityResource implements DatasetModel {
  @withDatabaseField()
  data_type!: string;

  @withDatabaseField({ isOptional: true })
  description?: string;

  @withDatabaseField()
  domain!: string;

  @withDatabaseField()
  frequency!: string;

  @withDatabaseField({ isOptional: true, type: DATA_TYPE.DATE })
  last_run_at?: Date;

  @withDatabaseField({ isOptional: true })
  last_run_error?: string;

  @withDatabaseField({ isOptional: true })
  last_run_status?: DATASET_RUN_STATUS;

  @withDatabaseField()
  name!: string;
}

export default Dataset;
