import { PingPage } from '@lib/frontend/http/pages/PingPage/PingPage';
import { type PingPagePropsModel } from '@lib/frontend/http/pages/PingPage/PingPage.models';
import { type LibraryPropsModel } from '@lib/frontend/library/components/Library/Library.models';

export const props: LibraryPropsModel<PingPagePropsModel> = {
  Component: PingPage,
  defaultProps: {},
  variants: [],
};
