import { type MarketRunSourceModel } from '@lib/model/quant/MarketRunSource/MarketRunSource.models';
import { type EntityResourceModel } from '@lib/model/resource/EntityResource/EntityResource.models';

export type MarketCollectionRunModel = EntityResourceModel & {
  domain: string;

  sources?: Array<MarketRunSourceModel>;
};
