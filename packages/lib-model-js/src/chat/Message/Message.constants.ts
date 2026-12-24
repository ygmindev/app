export const MESSAGE_RESOURCE_NAME = 'Message';

export enum MESSAGE_ROLE {
  ASSISTANT = 'assistant',
  SYSTEM = 'system',
  TOOL = 'tool',
  USER = 'user',
}

export enum MESSAGE_STATUS {
  COMPLETED = 'completed',
  FAILED = 'failed',
  STREAMING = 'streaming',
}
