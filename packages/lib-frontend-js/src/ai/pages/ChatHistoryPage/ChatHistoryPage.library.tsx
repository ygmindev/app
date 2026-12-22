import { ChatHistoryPage } from '@lib/frontend/ai/pages/ChatHistoryPage/ChatHistoryPage';
import { type ChatHistoryPagePropsModel } from '@lib/frontend/ai/pages/ChatHistoryPage/ChatHistoryPage.models';
import { type LibraryPropsModel } from '@lib/frontend/library/components/Library/Library.models';

export const props: LibraryPropsModel<ChatHistoryPagePropsModel> = {
  Component: ChatHistoryPage,
  defaultProps: {},
  variants: [],
};
