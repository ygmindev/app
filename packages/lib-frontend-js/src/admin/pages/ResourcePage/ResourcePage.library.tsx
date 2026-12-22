import { ResourcePage } from '@lib/frontend/admin/pages/ResourcePage/ResourcePage';
import { type ResourcePagePropsModel } from '@lib/frontend/admin/pages/ResourcePage/ResourcePage.models';
import { type LibraryPropsModel } from '@lib/frontend/library/components/Library/Library.models';

export const props: LibraryPropsModel<ResourcePagePropsModel> = {
  Component: ResourcePage,
  defaultProps: {},
  variants: [],
};
