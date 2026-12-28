import { type UseMarketCollectionRunResourceModel } from '@lib/frontend/quant/hooks/useMarketCollectionRunResource/useMarketCollectionRunResource.models';
import { MARKET_COLLECTION_RUN_RESOURCE_PARAMS } from '@lib/frontend/quant/resources/MarketCollectionRun/MarketCollectionRun.constants';
import { useResource } from '@lib/frontend/resource/hooks/useResource/useResource';
import { type MarketCollectionRunModel } from '@lib/model/quant/MarketCollectionRun/MarketCollectionRun.models';

export const useMarketCollectionRunResource = (): UseMarketCollectionRunResourceModel =>
  useResource<MarketCollectionRunModel>({
    ...MARKET_COLLECTION_RUN_RESOURCE_PARAMS,
  });
