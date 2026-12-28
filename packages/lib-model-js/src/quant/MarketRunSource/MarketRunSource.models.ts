import { type EmbeddedResourceModel } from '@lib/model/resource/EmbeddedResource/EmbeddedResource.models';

export type MarketRunSourceModel = EmbeddedResourceModel & {
  error?: string;

  n_records?: number;

  source: string;
};
