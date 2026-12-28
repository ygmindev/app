import { withContainer } from '@lib/backend/core/utils/withContainer/withContainer';
import { withResolver } from '@lib/backend/http/utils/withResolver/withResolver';
import { createEntityResourceResolver } from '@lib/backend/resource/utils/createEntityResourceResolver/createEntityResourceResolver';
import { ACCESS_LEVEL } from '@lib/model/auth/Access/Access.constants';
import { MARKET_COLLECTION_RUN_RESOURCE_NAME } from '@lib/model/quant/MarketCollectionRun/MarketCollectionRun.constants';
import { MarketCollectionRun } from '@lib/model/quant/MarketCollectionRun/MarketCollectionRun.entity';
import { type MarketCollectionRunModel } from '@lib/model/quant/MarketCollectionRun/MarketCollectionRun.models';
import { MarketCollectionRunImplementation } from '@lib/model/quant/MarketCollectionRun/MarketCollectionRunImplementation/MarketCollectionRunImplementation';
import { type MarketCollectionRunResolverModel } from '@lib/model/quant/MarketCollectionRun/MarketCollectionRunResolver/MarketCollectionRunResolver.models';

@withContainer()
@withResolver({ Resource: () => MarketCollectionRun })
export class MarketCollectionRunResolver
  extends createEntityResourceResolver<MarketCollectionRunModel>({
    access: { read: ACCESS_LEVEL.PUBLIC },
    name: MARKET_COLLECTION_RUN_RESOURCE_NAME,
    Resource: () => MarketCollectionRun,
    ResourceImplementation: MarketCollectionRunImplementation,
  })
  implements MarketCollectionRunResolverModel {}
