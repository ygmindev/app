import { Tile } from '@lib/frontend/core/components/Tile/Tile';
import { Wrapper } from '@lib/frontend/core/components/Wrapper/Wrapper';
import { type LFCModel } from '@lib/frontend/core/core.models';
import { DataBoundary } from '@lib/frontend/data/components/DataBoundary/DataBoundary';
import { useDatasetResource } from '@lib/frontend/quant/hooks/useDatasetResource/useDatasetResource';
import { DATASET_DATA_TYPE_ICON } from '@lib/frontend/quant/pages/DatasetPage/DatasetPage.constants';
import { type DatasetPagePropsModel } from '@lib/frontend/quant/pages/DatasetPage/DatasetPage.models';
import { useLayoutStyles } from '@lib/frontend/style/hooks/useLayoutStyles/useLayoutStyles';

export const DatasetPage: LFCModel<DatasetPagePropsModel> = ({ ...props }) => {
  const { wrapperProps } = useLayoutStyles({ props });
  const { getMany } = useDatasetResource();
  return (
    <DataBoundary
      {...wrapperProps}
      id="datasets"
      isVerticalScrollable
      p
      query={getMany}>
      {({ data }) => (
        <Wrapper s>
          {data?.result?.items?.map((v) => (
            <Tile
              description={v.description}
              icon={v.data_type ? DATASET_DATA_TYPE_ICON[v.data_type] : undefined}
              key={v._id}
              title={v.name}
            />
          ))}
        </Wrapper>
      )}
    </DataBoundary>
  );
};
