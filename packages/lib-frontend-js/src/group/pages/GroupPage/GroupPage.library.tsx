import { GroupPage } from '@lib/frontend/group/pages/GroupPage/GroupPage';
import { type GroupPagePropsModel } from '@lib/frontend/group/pages/GroupPage/GroupPage.models';
import { type LibraryPropsModel } from '@lib/frontend/library/components/Library/Library.models';

export const props: LibraryPropsModel<GroupPagePropsModel> = {
  Component: GroupPage,
  defaultProps: {},
  variants: [],
};
