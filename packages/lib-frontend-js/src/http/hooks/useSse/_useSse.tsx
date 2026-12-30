import {
  type _UseSseModel,
  type _UseSseParamsModel,
} from '@lib/frontend/http/hooks/useSse/_useSse.models';
import { readSse } from '@lib/frontend/http/utils/readSse/readSse';
import { uri } from '@lib/shared/http/utils/uri/uri';
import { useCallback, useEffect, useRef, useState } from 'react';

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
    handleClose(); // prevent double-connections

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
