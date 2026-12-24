import { type LLM_PAYLOAD_TYPE } from '@lib/model/ai/LlmPayload/LlmPayload.constants';
import { type MESSAGE_ROLE } from '@lib/model/chat/Message/Message.constants';
import { type DateTime } from '@lib/shared/datetime/utils/DateTime/DateTime';

export type LlmPayloadModel = {
  chat_id: string;
  created: DateTime;
  message_id: string;
  role?: MESSAGE_ROLE;
  text?: string;
  type: LLM_PAYLOAD_TYPE;
};
