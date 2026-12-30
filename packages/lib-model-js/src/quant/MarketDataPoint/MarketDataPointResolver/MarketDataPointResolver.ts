import { withContainer } from '@lib/backend/core/utils/withContainer/withContainer';
import { withResolver } from '@lib/backend/http/utils/withResolver/withResolver';
import { createEntityResourceResolver } from '@lib/backend/resource/utils/createEntityResourceResolver/createEntityResourceResolver';
import { ACCESS_LEVEL } from '@lib/model/auth/Access/Access.constants';
import { MARKET_DATA_POINT_RESOURCE_NAME } from '@lib/model/quant/MarketDataPoint/MarketDataPoint.constants';
import { MarketDataPoint } from '@lib/model/quant/MarketDataPoint/MarketDataPoint.entity';
import { type MarketDataPointModel } from '@lib/model/quant/MarketDataPoint/MarketDataPoint.models';
import { MarketDataPointImplementation } from '@lib/model/quant/MarketDataPoint/MarketDataPointImplementation/MarketDataPointImplementation';
import { type MarketDataPointResolverModel } from '@lib/model/quant/MarketDataPoint/MarketDataPointResolver/MarketDataPointResolver.models';

@withContainer()
@withResolver({ Resource: () => MarketDataPoint })
export class MarketDataPointResolver
  extends createEntityResourceResolver<MarketDataPointModel>({
    access: { read: ACCESS_LEVEL.PUBLIC },
    name: MARKET_DATA_POINT_RESOURCE_NAME,
    Resource: () => MarketDataPoint,
    ResourceImplementation: MarketDataPointImplementation,
  })
  implements MarketDataPointResolverModel {}
