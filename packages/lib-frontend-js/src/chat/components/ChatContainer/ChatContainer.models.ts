import { type ChatFormPropsModel } from '@lib/frontend/chat/components/ChatForm/ChatForm.models';
import { type ChatModel } from '@lib/model/chat/Chat/Chat.models';
import { type MessageModel } from '@lib/model/chat/Message/Message.models';
import { type UserModel } from '@lib/model/user/User/User.models';
import { type ReactElement } from 'react';

export type ChatContainerPropsModel = {
  chat?: Partial<ChatModel>;
  chatFormElement?: ReactElement<ChatFormPropsModel>;
  currentUser?: Partial<UserModel>;
  onSubmit?(message: Partial<MessageModel>): Promise<void>;
};
