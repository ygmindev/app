import { type LFCModel } from '@lib/frontend/core/core.models';
import { type DatasetTablePropsModel } from '@lib/frontend/quant/containers/DatasetTable/DatasetTable.models';
import { useDatasetResource } from '@lib/frontend/quant/hooks/useDatasetResource/useDatasetResource';
import { DATASET_RESOURCE_PARAMS } from '@lib/frontend/quant/resources/Dataset/Dataset.constants';
import { ResourceTable } from '@lib/frontend/resource/components/ResourceTable/ResourceTable';
import { useLayoutStyles } from '@lib/frontend/style/hooks/useLayoutStyles/useLayoutStyles';
import { type DatasetModel } from '@lib/model/quant/Dataset/Dataset.models';

export const DatasetTable: LFCModel<DatasetTablePropsModel> = ({ ...props }) => {
  const { wrapperProps } = useLayoutStyles({ props });
  const implementation = useDatasetResource();
  return (
    <ResourceTable<DatasetModel>
      {...wrapperProps}
      {...DATASET_RESOURCE_PARAMS}
      implementation={implementation}
      isCreatable={false}
      isDeletable={false}
    />
  );
};
