import { type MarketDataPointModel } from '@lib/model/quant/MarketDataPoint/MarketDataPoint.models';
import { type EntityResourceImplementationModel } from '@lib/model/resource/EntityResource/EntityResourceImplementation/EntityResourceImplementation.models';

export type MarketDataPointImplementationModel =
  EntityResourceImplementationModel<MarketDataPointModel>;
