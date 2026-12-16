import { PreviewList } from '@lib/frontend/core/components/PreviewList/PreviewList';
import { type PreviewListPropsModel } from '@lib/frontend/core/components/PreviewList/PreviewList.models';
import { type LibraryPropsModel } from '@lib/frontend/library/components/Library/Library.models';
import { type WithIdModel } from '@lib/shared/core/utils/withId/withId.models';

export const props: LibraryPropsModel<PreviewListPropsModel<WithIdModel>> = {
  Component: PreviewList,
  defaultProps: {},
  variants: [],
};
