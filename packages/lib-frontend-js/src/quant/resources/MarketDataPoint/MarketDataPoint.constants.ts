import { type ResourceParamsModel } from '@lib/frontend/resource/resource.models';
import { MARKET_DATA_POINT_RESOURCE_NAME } from '@lib/model/quant/MarketDataPoint/MarketDataPoint.constants';
import { type MarketDataPointModel } from '@lib/model/quant/MarketDataPoint/MarketDataPoint.models';
import { DATA_TYPE } from '@lib/shared/data/data.constants';

export const MARKET_DATA_POINT_RESOURCE_PARAMS = {
  fields: [
    { id: 'record_key' },
    { id: 'field_name' },
    { id: 'value', type: DATA_TYPE.NUMBER },
    { id: 'value_text' },
    { id: 'raw_value' },
    { id: 'as_of_date', type: DATA_TYPE.DATE },
    { id: 'source' },
    { id: 'source_url' },
  ],
  name: MARKET_DATA_POINT_RESOURCE_NAME,
} satisfies ResourceParamsModel<MarketDataPointModel>;
