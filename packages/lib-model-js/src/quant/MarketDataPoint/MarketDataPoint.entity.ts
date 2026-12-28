import { withDatabaseEntity } from '@lib/backend/resource/utils/withDatabaseEntity/withDatabaseEntity';
import { withDatabaseField } from '@lib/backend/resource/utils/withDatabaseField/withDatabaseField';
import { MARKET_DATA_POINT_RESOURCE_NAME } from '@lib/model/quant/MarketDataPoint/MarketDataPoint.constants';
import { type MarketDataPointModel } from '@lib/model/quant/MarketDataPoint/MarketDataPoint.models';
import { EntityResource } from '@lib/model/resource/EntityResource/EntityResource';
import { DATA_TYPE } from '@lib/shared/data/data.constants';

@withDatabaseEntity({ name: MARKET_DATA_POINT_RESOURCE_NAME })
export class MarketDataPoint extends EntityResource implements MarketDataPointModel {
  @withDatabaseField({ type: DATA_TYPE.DATE })
  as_of_date!: Date;

  @withDatabaseField()
  domain!: string;

  @withDatabaseField()
  field_name!: string;

  @withDatabaseField({ isOptional: true })
  raw_value?: string;

  @withDatabaseField()
  record_key!: string;

  @withDatabaseField()
  run_id!: string;

  @withDatabaseField()
  source!: string;

  @withDatabaseField()
  source_url!: string;

  @withDatabaseField({ isOptional: true, type: DATA_TYPE.NUMBER })
  value?: number;

  @withDatabaseField({ isOptional: true })
  value_text?: string;
}

export default MarketDataPoint;
