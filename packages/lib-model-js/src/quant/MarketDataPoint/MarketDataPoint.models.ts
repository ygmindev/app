import { type EntityResourceModel } from '@lib/model/resource/EntityResource/EntityResource.models';

export type MarketDataPointModel = EntityResourceModel & {
  as_of_date: Date;

  domain: string;

  field_name: string;

  raw_value?: string;

  record_key: string;

  run_id: string;

  source: string;

  source_url: string;

  value?: number;

  value_text?: string;
};
