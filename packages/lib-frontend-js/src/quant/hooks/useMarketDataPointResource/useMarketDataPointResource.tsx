import { type UseMarketDataPointResourceModel } from '@lib/frontend/quant/hooks/useMarketDataPointResource/useMarketDataPointResource.models';
import { MARKET_DATA_POINT_RESOURCE_PARAMS } from '@lib/frontend/quant/resources/MarketDataPoint/MarketDataPoint.constants';
import { useResource } from '@lib/frontend/resource/hooks/useResource/useResource';
import { type MarketDataPointModel } from '@lib/model/quant/MarketDataPoint/MarketDataPoint.models';

export const useMarketDataPointResource = (): UseMarketDataPointResourceModel =>
  useResource<MarketDataPointModel>({
    ...MARKET_DATA_POINT_RESOURCE_PARAMS,
  });
