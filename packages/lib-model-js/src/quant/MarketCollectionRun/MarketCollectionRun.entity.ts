import { withDatabaseEntity } from '@lib/backend/resource/utils/withDatabaseEntity/withDatabaseEntity';
import { withDatabaseField } from '@lib/backend/resource/utils/withDatabaseField/withDatabaseField';
import { withEmbeddedField } from '@lib/backend/resource/utils/withEmbeddedField/withEmbeddedField';
import { MARKET_COLLECTION_RUN_RESOURCE_NAME } from '@lib/model/quant/MarketCollectionRun/MarketCollectionRun.constants';
import { type MarketCollectionRunModel } from '@lib/model/quant/MarketCollectionRun/MarketCollectionRun.models';
import { MarketRunSource } from '@lib/model/quant/MarketRunSource/MarketRunSource.entity';
import { type MarketRunSourceModel } from '@lib/model/quant/MarketRunSource/MarketRunSource.models';
import { EntityResource } from '@lib/model/resource/EntityResource/EntityResource';

@withDatabaseEntity({
  name: MARKET_COLLECTION_RUN_RESOURCE_NAME,
})
export class MarketCollectionRun extends EntityResource implements MarketCollectionRunModel {
  @withDatabaseField()
  domain!: string;

  @withEmbeddedField({ Resource: () => MarketRunSource })
  sources?: Array<MarketRunSourceModel>;
}

export default MarketCollectionRun;
