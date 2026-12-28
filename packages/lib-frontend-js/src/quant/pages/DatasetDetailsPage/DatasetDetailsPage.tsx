import { type LFCModel } from '@lib/frontend/core/core.models';
import { DataBoundary } from '@lib/frontend/data/components/DataBoundary/DataBoundary';
import { useDatasetResource } from '@lib/frontend/quant/hooks/useDatasetResource/useDatasetResource';
import { useMarketCollectionRunResource } from '@lib/frontend/quant/hooks/useMarketCollectionRunResource/useMarketCollectionRunResource';
import {
  type DatasetDetailsPageParamsModel,
  type DatasetDetailsPagePropsModel,
} from '@lib/frontend/quant/pages/DatasetDetailsPage/DatasetDetailsPage.models';
import { DATASET } from '@lib/frontend/quant/quant.constants';
import { MARKET_COLLECTION_RUN_RESOURCE_PARAMS } from '@lib/frontend/quant/resources/MarketCollectionRun/MarketCollectionRun.constants';
import { ResourceTable } from '@lib/frontend/resource/components/ResourceTable/ResourceTable';
import { useRouter } from '@lib/frontend/route/hooks/useRouter/useRouter';
import { useLayoutStyles } from '@lib/frontend/style/hooks/useLayoutStyles/useLayoutStyles';
import { type MarketCollectionRunModel } from '@lib/model/quant/MarketCollectionRun/MarketCollectionRun.models';

export const DatasetDetailsPage: LFCModel<DatasetDetailsPagePropsModel> = ({ ...props }) => {
  const { wrapperProps } = useLayoutStyles({ props });
  const { location } = useRouter<DatasetDetailsPageParamsModel>();
  const { get } = useDatasetResource();
  const runImplementation = useMarketCollectionRunResource();
  return (
    <DataBoundary
      {...wrapperProps}
      flex
      id={`${DATASET}.${location.params?.id}`}
      p
      query={async () =>
        location.params?.id ? (await get({ id: location.params.id })).result : undefined
      }>
      {({ data }) =>
        data?.domain ? (
          <ResourceTable<MarketCollectionRunModel>
            {...MARKET_COLLECTION_RUN_RESOURCE_PARAMS}
            defaultFilters={{ domain: [{ field: 'domain', value: data.domain }] }}
            flex
            implementation={runImplementation}
            isCreatable={false}
            isDeletable={false}
            isEditable={false}
          />
        ) : null
      }
    </DataBoundary>
  );
};
