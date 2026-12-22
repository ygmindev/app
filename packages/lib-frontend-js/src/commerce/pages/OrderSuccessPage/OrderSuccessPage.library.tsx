import { OrderSuccessPage } from '@lib/frontend/commerce/pages/OrderSuccessPage/OrderSuccessPage';
import { type OrderSuccessPagePropsModel } from '@lib/frontend/commerce/pages/OrderSuccessPage/OrderSuccessPage.models';
import { type LibraryPropsModel } from '@lib/frontend/library/components/Library/Library.models';

export const props: LibraryPropsModel<OrderSuccessPagePropsModel> = {
  Component: OrderSuccessPage,
  defaultProps: {},
  variants: [],
};
