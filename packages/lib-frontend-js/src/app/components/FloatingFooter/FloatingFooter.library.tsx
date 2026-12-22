import { FloatingFooter } from '@lib/frontend/app/components/FloatingFooter/FloatingFooter';
import { type FloatingFooterPropsModel } from '@lib/frontend/app/components/FloatingFooter/FloatingFooter.models';
import { type LibraryPropsModel } from '@lib/frontend/library/components/Library/Library.models';

export const props: LibraryPropsModel<FloatingFooterPropsModel> = {
  Component: FloatingFooter,
  defaultProps: {},
  variants: [],
};
