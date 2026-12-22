import { MessageContainer } from '@lib/frontend/chat/components/MessageContainer/MessageContainer';
import { type MessageContainerPropsModel } from '@lib/frontend/chat/components/MessageContainer/MessageContainer.models';
import { type LibraryPropsModel } from '@lib/frontend/library/components/Library/Library.models';

export const props: LibraryPropsModel<MessageContainerPropsModel> = {
  Component: MessageContainer,
  defaultProps: {},
  variants: [],
};
