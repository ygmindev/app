import {
  type _UseSseModel,
  type _UseSseParamsModel,
  type SseEventModel,
} from '@lib/frontend/http/hooks/useSse/_useSse.models';
import { uri } from '@lib/shared/http/utils/uri/uri';
import { useCallback, useEffect, useRef, useState } from 'react';

const parseEvent = (block: string): SseEventModel => {
  const data: Array<string> = [];
  let event = 'message';
  block.split('\n').forEach((line) => {
    const index = line.indexOf(':');
    const key = index < 0 ? line : line.slice(0, index);
    const value = index < 0 ? '' : line.slice(index + 1).replace(/^ /, '');
    key === 'data' && data.push(value);
    key === 'event' && value && (event = value);
  });
  return { data: data.join('\n'), event };
};

/** reads the server-sent events of a response, as `EventSource` cannot send headers */
async function* readSse(stream: ReadableStream<Uint8Array>): AsyncGenerator<SseEventModel, void> {
  const reader = stream.getReader();
  const decoder = new TextDecoder();
  let buffer = '';
  try {
    for (;;) {
      const { done, value } = await reader.read();
      if (done) return;
      buffer = `${buffer}${decoder.decode(value, { stream: true })}`.replace(/\r\n/g, '\n');
      const blocks = buffer.split('\n\n');
      buffer = blocks.pop() ?? '';
      for (const block of blocks) {
        // skips comments, which only keep the connection open
        if (/^(data|event)/m.test(block)) yield parseEvent(block);
      }
    }
  } finally {
    await reader.cancel().catch(() => undefined);
  }
}

export const _useSse = ({
  getHeaders,
  handlers,
  isActive = false,
  onError,
  uri: uriParams,
}: _UseSseParamsModel): _UseSseModel => {
  const controllerRef = useRef<AbortController>(null);
  const [isOpen, isOpenSet] = useState<boolean>(false);

  const getHeadersRef = useRef(getHeaders);
  getHeadersRef.current = getHeaders;

  const handlersRef = useRef(handlers);
  handlersRef.current = handlers;

  const onErrorRef = useRef(onError);
  onErrorRef.current = onError;

  const handleClose = useCallback((): void => {
    if (!controllerRef.current) return;
    controllerRef.current.abort();
    controllerRef.current = null;
    isOpenSet(false);
  }, []);

  const handleOpen = useCallback((): void => {
    handleClose();

    const controller = new AbortController();
    const { signal } = controller;
    controllerRef.current = controller;

    const read = async (): Promise<void> => {
      try {
        const headers = await getHeadersRef.current?.();
        if (signal.aborted) return;
        const response = await fetch(uri(uriParams), {
          headers: { ...headers, Accept: 'text/event-stream' },
          signal,
        });
        if (!response.ok || !response.body) {
          throw new Error(`failed to open the stream: ${response.status}`);
        }
        isOpenSet(true);
        for await (const { data, event } of readSse(response.body)) {
          if (signal.aborted || event === 'done') return;
          try {
            handlersRef.current?.[event]?.(JSON.parse(data) as never, handleClose);
          } catch (e) {
            console.error(e);
            onErrorRef.current?.(e as Error);
          }
        }
      } catch (e) {
        !signal.aborted && onErrorRef.current?.(e as Error);
      } finally {
        controllerRef.current === controller && handleClose();
      }
    };
    void read();
  }, [JSON.stringify(uriParams), handleClose]);

  useEffect(() => {
    if (!isActive) return;
    handleOpen();
    return handleClose;
  }, [isActive, handleOpen]);

  return { isOpen, subscribe: handleOpen, unsubscribe: handleClose };
};
