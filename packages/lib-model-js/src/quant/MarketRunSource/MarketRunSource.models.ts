import { type EmbeddedResourceModel } from '@lib/model/resource/EmbeddedResource/EmbeddedResource.models';

export type MarketRunSourceModel = EmbeddedResourceModel & {
  completed_at?: Date;

  error?: string;

  incomplete_keys?: Array<string>;

  missing_keys?: Array<string>;

  n_observations?: number;

  n_records?: number;

  source: string;

  target_keys?: Array<string>;
};
