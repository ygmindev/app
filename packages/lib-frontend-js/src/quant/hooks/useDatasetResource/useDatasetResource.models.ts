import { type UseResourceModel } from '@lib/frontend/resource/hooks/useResource/useResource.models';
import { type DatasetModel } from '@lib/model/quant/Dataset/Dataset.models';
import { type IdInputModel } from '@lib/model/resource/IdInput/IdInput.models';

export type UseDatasetResourceModel = UseResourceModel<DatasetModel> & {
  runJob(input: IdInputModel): Promise<boolean>;
};
