export type ReadSseParamsModel = ReadableStream<Uint8Array>;

export type SseEventModel = {
  data: string;
  event: string;
};

export type ReadSseModel = AsyncGenerator<SseEventModel, void>;
