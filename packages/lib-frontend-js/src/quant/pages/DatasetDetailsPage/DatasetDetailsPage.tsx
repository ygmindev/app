import { Button } from '@lib/frontend/core/components/Button/Button';
import { Modal } from '@lib/frontend/core/components/Modal/Modal';
import { Wrapper } from '@lib/frontend/core/components/Wrapper/Wrapper';
import { type LFCModel } from '@lib/frontend/core/core.models';
import { DataBoundary } from '@lib/frontend/data/components/DataBoundary/DataBoundary';
import { useMutation } from '@lib/frontend/data/hooks/useMutation/useMutation';
import { useTranslation } from '@lib/frontend/locale/hooks/useTranslation/useTranslation';
import { useNotification } from '@lib/frontend/notification/hooks/useNotification/useNotification';
import { MarketRunData } from '@lib/frontend/quant/containers/MarketRunData/MarketRunData';
import { useDatasetResource } from '@lib/frontend/quant/hooks/useDatasetResource/useDatasetResource';
import { useMarketCollectionRunResource } from '@lib/frontend/quant/hooks/useMarketCollectionRunResource/useMarketCollectionRunResource';
import { DATASET_DETAILS_MODAL_WIDTH } from '@lib/frontend/quant/pages/DatasetDetailsPage/DatasetDetailsPage.constants';
import {
  type DatasetDetailsPageParamsModel,
  type DatasetDetailsPagePropsModel,
} from '@lib/frontend/quant/pages/DatasetDetailsPage/DatasetDetailsPage.models';
import { DATASETS, QUANT } from '@lib/frontend/quant/quant.constants';
import { MARKET_COLLECTION_RUN_RESOURCE_PARAMS } from '@lib/frontend/quant/resources/MarketCollectionRun/MarketCollectionRun.constants';
import { ResourceTable } from '@lib/frontend/resource/components/ResourceTable/ResourceTable';
import { useRouter } from '@lib/frontend/route/hooks/useRouter/useRouter';
import { useStore } from '@lib/frontend/state/hooks/useStore/useStore';
import { useLayoutStyles } from '@lib/frontend/style/hooks/useLayoutStyles/useLayoutStyles';
import { type MarketCollectionRunModel } from '@lib/model/quant/MarketCollectionRun/MarketCollectionRun.models';
import { type PartialModel } from '@lib/shared/core/core.models';
import { useState } from 'react';

export const DatasetDetailsPage: LFCModel<DatasetDetailsPagePropsModel> = ({ ...props }) => {
  const { wrapperProps } = useLayoutStyles({ props });
  const { location } = useRouter<DatasetDetailsPageParamsModel>();
  const { t } = useTranslation([QUANT]);
  const { success } = useNotification();
  const { get, runJob } = useDatasetResource();
  const runImplementation = useMarketCollectionRunResource();
  const [deviceWidth] = useStore('app.dimension.width');
  const [run, runSet] = useState<PartialModel<MarketCollectionRunModel>>();
  const datasetId = location.params?.id;
  const { isLoading, mutate: runNow } = useMutation(`${DATASETS}.runJob`, async () => {
    const isQueued = datasetId ? await runJob({ id: datasetId }) : false;
    if (isQueued) void success({ description: t('quant:runQueued') });
    return isQueued;
  });
  return (
    <DataBoundary
      {...wrapperProps}
      flex
      id={`${DATASETS}.${datasetId}`}
      p
      query={async () => (datasetId ? (await get({ id: datasetId })).result : undefined)}>
      {({ data }) =>
        data?.domain ? (
          <>
            <Wrapper
              isAlign
              isRow
              s>
              <Button
                onPress={async () => {
                  if (!isLoading) await runNow();
                }}>
                {t('quant:runNow')}
              </Button>
            </Wrapper>

            <ResourceTable<MarketCollectionRunModel>
              {...MARKET_COLLECTION_RUN_RESOURCE_PARAMS}
              defaultFilters={{ domain: [{ field: 'domain', value: data.domain }] }}
              flex
              implementation={runImplementation}
              isCreatable={false}
              isDeletable={false}
              isEditable={false}
              onRowPress={runSet}
            />

            <Modal
              isFullSize
              isOpen={!!run}
              isScrollable={false}
              onToggle={(isOpen) => !isOpen && runSet(undefined)}
              title={() => data.name ?? data.domain ?? ''}
              width={Math.min(
                deviceWidth ?? DATASET_DETAILS_MODAL_WIDTH,
                DATASET_DETAILS_MODAL_WIDTH,
              )}>
              {run && (
                <MarketRunData
                  flex
                  run={run}
                />
              )}
            </Modal>
          </>
        ) : null
      }
    </DataBoundary>
  );
};
