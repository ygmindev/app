import { DraggableList } from '@lib/frontend/core/components/DraggableList/DraggableList';
import { type DraggableListPropsModel } from '@lib/frontend/core/components/DraggableList/DraggableList.models';
import { type LibraryPropsModel } from '@lib/frontend/library/components/Library/Library.models';
import { type WithIdModel } from '@lib/shared/core/utils/withId/withId.models';

export const props: LibraryPropsModel<DraggableListPropsModel<WithIdModel>> = {
  Component: DraggableList,
  defaultProps: {},
  variants: [],
};
