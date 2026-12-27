import { type UseDatasetResourceModel } from '@lib/frontend/quant/hooks/useDatasetResource/useDatasetResource.models';
import { DATASET_RESOURCE_PARAMS } from '@lib/frontend/quant/resources/Dataset/Dataset.constants';
import { useResource } from '@lib/frontend/resource/hooks/useResource/useResource';
import { type DatasetModel } from '@lib/model/quant/Dataset/Dataset.models';

export const useDatasetResource = (): UseDatasetResourceModel =>
  useResource<DatasetModel>({
    ...DATASET_RESOURCE_PARAMS,
  });
