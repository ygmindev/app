import { withContainer } from '@lib/backend/core/utils/withContainer/withContainer';
import { createEntityResourceImplementation } from '@lib/backend/resource/utils/createEntityResourceImplementation/createEntityResourceImplementation';
import { MARKET_DATA_POINT_RESOURCE_NAME } from '@lib/model/quant/MarketDataPoint/MarketDataPoint.constants';
import { MarketDataPoint } from '@lib/model/quant/MarketDataPoint/MarketDataPoint.entity';
import { type MarketDataPointModel } from '@lib/model/quant/MarketDataPoint/MarketDataPoint.models';
import { type MarketDataPointImplementationModel } from '@lib/model/quant/MarketDataPoint/MarketDataPointImplementation/MarketDataPointImplementation.models';

@withContainer()
export class MarketDataPointImplementation
  extends createEntityResourceImplementation<MarketDataPointModel>({
    name: MARKET_DATA_POINT_RESOURCE_NAME,
    Resource: MarketDataPoint,
  })
  implements MarketDataPointImplementationModel {}
