import { type WrapperPropsModel } from '@lib/frontend/core/components/Wrapper/Wrapper.models';
import { type MarketCollectionRunModel } from '@lib/model/quant/MarketCollectionRun/MarketCollectionRun.models';
import { type PartialModel } from '@lib/shared/core/core.models';

export type MarketRunDataPropsModel = WrapperPropsModel & {
  run: PartialModel<MarketCollectionRunModel>;
};
