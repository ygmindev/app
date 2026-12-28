import { withContainer } from '@lib/backend/core/utils/withContainer/withContainer';
import { createEntityResourceImplementation } from '@lib/backend/resource/utils/createEntityResourceImplementation/createEntityResourceImplementation';
import { MARKET_COLLECTION_RUN_RESOURCE_NAME } from '@lib/model/quant/MarketCollectionRun/MarketCollectionRun.constants';
import { MarketCollectionRun } from '@lib/model/quant/MarketCollectionRun/MarketCollectionRun.entity';
import { type MarketCollectionRunModel } from '@lib/model/quant/MarketCollectionRun/MarketCollectionRun.models';
import { type MarketCollectionRunImplementationModel } from '@lib/model/quant/MarketCollectionRun/MarketCollectionRunImplementation/MarketCollectionRunImplementation.models';

@withContainer()
export class MarketCollectionRunImplementation
  extends createEntityResourceImplementation<MarketCollectionRunModel>({
    name: MARKET_COLLECTION_RUN_RESOURCE_NAME,
    Resource: MarketCollectionRun,
  })
  implements MarketCollectionRunImplementationModel {}
