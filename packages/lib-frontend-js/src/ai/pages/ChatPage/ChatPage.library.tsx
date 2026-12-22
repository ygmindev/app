import { ChatPage } from '@lib/frontend/ai/pages/ChatPage/ChatPage';
import { type ChatPagePropsModel } from '@lib/frontend/ai/pages/ChatPage/ChatPage.models';
import { type LibraryPropsModel } from '@lib/frontend/library/components/Library/Library.models';

export const props: LibraryPropsModel<ChatPagePropsModel> = {
  Component: ChatPage,
  defaultProps: {},
  variants: [],
};
