import { type RefModel } from '@lib/backend/resource/utils/RefModel/RefModel.models';
import { type ProtectedResourceModel } from '@lib/model/auth/ProtectedResource/ProtectedResource.models';
import { type ChatModel } from '@lib/model/chat/Chat/Chat.models';
import { type ContentModel } from '@lib/model/chat/Content/Content.models';
import { type MESSAGE_ROLE, type MESSAGE_STATUS } from '@lib/model/chat/Message/Message.constants';

export type MessageModel = ProtectedResourceModel & {
  chat?: RefModel<ChatModel>;

  content?: Array<ContentModel>;

  role?: MESSAGE_ROLE;

  status?: MESSAGE_STATUS;

  text?: string;
};
