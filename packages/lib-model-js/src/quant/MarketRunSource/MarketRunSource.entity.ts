import { withDatabaseField } from '@lib/backend/resource/utils/withDatabaseField/withDatabaseField';
import { withEmbeddedEntity } from '@lib/backend/resource/utils/withEmbeddedEntity/withEmbeddedEntity';
import { MARKET_RUN_SOURCE_RESOURCE_NAME } from '@lib/model/quant/MarketRunSource/MarketRunSource.constants';
import { type MarketRunSourceModel } from '@lib/model/quant/MarketRunSource/MarketRunSource.models';
import { EmbeddedResource } from '@lib/model/resource/EmbeddedResource/EmbeddedResource';
import { DATA_TYPE } from '@lib/shared/data/data.constants';

@withEmbeddedEntity({ name: MARKET_RUN_SOURCE_RESOURCE_NAME })
export class MarketRunSource extends EmbeddedResource implements MarketRunSourceModel {
  @withDatabaseField({ isOptional: true, type: DATA_TYPE.DATE })
  completed_at?: Date;

  @withDatabaseField({ isOptional: true })
  error?: string;

  @withDatabaseField({ isArray: true, isOptional: true })
  incomplete_keys?: Array<string>;

  @withDatabaseField({ isArray: true, isOptional: true })
  missing_keys?: Array<string>;

  @withDatabaseField({ isOptional: true, type: DATA_TYPE.NUMBER })
  n_observations?: number;

  @withDatabaseField({ isOptional: true, type: DATA_TYPE.NUMBER })
  n_records?: number;

  @withDatabaseField()
  source!: string;

  @withDatabaseField({ isArray: true, isOptional: true })
  target_keys?: Array<string>;
}

export default MarketRunSource;
