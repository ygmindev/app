import { WrappedList } from '@lib/frontend/core/components/WrappedList/WrappedList';
import { type WrappedListPropsModel } from '@lib/frontend/core/components/WrappedList/WrappedList.models';
import { type LibraryPropsModel } from '@lib/frontend/library/components/Library/Library.models';

export const props: LibraryPropsModel<WrappedListPropsModel<unknown>> = {
  Component: WrappedList,
  defaultProps: {},
  variants: [],
};
