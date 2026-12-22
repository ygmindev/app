import { KfnMembersPage } from '@lib/frontend/kfn/pages/KfnMembersPage/KfnMembersPage';
import { type KfnMembersPagePropsModel } from '@lib/frontend/kfn/pages/KfnMembersPage/KfnMembersPage.models';
import { type LibraryPropsModel } from '@lib/frontend/library/components/Library/Library.models';

export const props: LibraryPropsModel<KfnMembersPagePropsModel> = {
  Component: KfnMembersPage,
  defaultProps: {},
  variants: [],
};
