import { type LibraryPropsModel } from '@lib/frontend/library/components/Library/Library.models';
import { MarketRunData } from '@lib/frontend/quant/containers/MarketRunData/MarketRunData';
import { type MarketRunDataPropsModel } from '@lib/frontend/quant/containers/MarketRunData/MarketRunData.models';

export const props: LibraryPropsModel<MarketRunDataPropsModel> = {
  Component: MarketRunData,
  defaultProps: { run: {} },
  variants: [],
};
