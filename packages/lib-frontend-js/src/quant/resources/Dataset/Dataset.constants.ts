import { type ResourceParamsModel } from '@lib/frontend/resource/resource.models';
import { DATASET_RESOURCE_NAME } from '@lib/model/quant/Dataset/Dataset.constants';
import { type DatasetModel } from '@lib/model/quant/Dataset/Dataset.models';
import { DATA_TYPE } from '@lib/shared/data/data.constants';

export const DATASET_RESOURCE_PARAMS = {
  fields: [
    { id: 'domain' },
    { id: 'name' },
    { id: 'description' },
    { id: 'frequency' },
    { id: 'data_type' },
    { id: 'last_run_status' },
    { id: 'last_run_at', type: DATA_TYPE.DATE },
  ],
  name: DATASET_RESOURCE_NAME,
} satisfies ResourceParamsModel<DatasetModel>;
