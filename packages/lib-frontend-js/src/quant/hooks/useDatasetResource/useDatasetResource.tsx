import { useGraphql } from '@lib/frontend/data/hooks/useGraphql/useGraphql';
import { type UseDatasetResourceModel } from '@lib/frontend/quant/hooks/useDatasetResource/useDatasetResource.models';
import { DATASET_RESOURCE_PARAMS } from '@lib/frontend/quant/resources/Dataset/Dataset.constants';
import { useResource } from '@lib/frontend/resource/hooks/useResource/useResource';
import { DATASET_RUN_JOB } from '@lib/model/quant/Dataset/Dataset.constants';
import { type DatasetModel } from '@lib/model/quant/Dataset/Dataset.models';
import { ID_INPUT } from '@lib/model/resource/IdInput/IdInput.constants';
import { type IdInputModel } from '@lib/model/resource/IdInput/IdInput.models';

export const useDatasetResource = (): UseDatasetResourceModel => {
  const implementation = useResource<DatasetModel>({
    ...DATASET_RESOURCE_PARAMS,
  });
  const { query } = useGraphql();
  return {
    ...implementation,
    runJob: async (input) => {
      const output = await query<boolean, { input: IdInputModel }>({
        fields: [],
        name: DATASET_RUN_JOB,
        params: { input: ID_INPUT },
        variables: { input },
      });
      return output ?? false;
    },
  };
};
