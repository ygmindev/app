import { type DATASET_RUN_STATUS } from '@lib/model/quant/Dataset/Dataset.constants';
import { type EntityResourceModel } from '@lib/model/resource/EntityResource/EntityResource.models';

export type DatasetModel = EntityResourceModel & {
  data_type: string;

  description?: string;

  domain: string;

  frequency: string;

  last_run_at?: Date;

  last_run_error?: string;

  last_run_status?: DATASET_RUN_STATUS;

  name: string;
};
