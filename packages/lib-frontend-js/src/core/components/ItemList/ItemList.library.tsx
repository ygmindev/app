import { ItemList } from '@lib/frontend/core/components/ItemList/ItemList';
import { type ItemListPropsModel } from '@lib/frontend/core/components/ItemList/ItemList.models';
import { type LibraryPropsModel } from '@lib/frontend/library/components/Library/Library.models';
import { type WithIdModel } from '@lib/shared/core/utils/withId/withId.models';

export const props: LibraryPropsModel<ItemListPropsModel<WithIdModel>> = {
  Component: ItemList,
  defaultProps: {},
  variants: [],
};
