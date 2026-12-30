import { type UriModel } from '@lib/shared/route/route.models';

export type _UseSseParamsModel = {
  handlers?: Record<string, (data: never, onClose: () => void) => void>;
  isActive?: boolean;
  uri: UriModel;
  getHeaders?(): Promise<Record<string, string>>;
  onError?(error: Error): void;
};

export type SseEventModel = {
  data: string;
  event: string;
};

export type _UseSseModel = {
  isOpen?: boolean;
  subscribe(): void;
  unsubscribe(): void;
};
