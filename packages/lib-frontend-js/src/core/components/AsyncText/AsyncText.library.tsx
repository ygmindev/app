import { AsyncText } from '@lib/frontend/core/components/AsyncText/AsyncText';
import { type AsyncTextPropsModel } from '@lib/frontend/core/components/AsyncText/AsyncText.models';
import { type LibraryPropsModel } from '@lib/frontend/library/components/Library/Library.models';

export const props: LibraryPropsModel<AsyncTextPropsModel> = {
  Component: AsyncText,
  defaultProps: {},
  variants: [],
};
