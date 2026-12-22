import { ScrollBar } from '@lib/frontend/core/components/ScrollBar/ScrollBar';
import { type ScrollBarPropsModel } from '@lib/frontend/core/components/ScrollBar/ScrollBar.models';
import { type LibraryPropsModel } from '@lib/frontend/library/components/Library/Library.models';

export const props: LibraryPropsModel<ScrollBarPropsModel> = {
  Component: ScrollBar,
  defaultProps: {},
  variants: [],
};
