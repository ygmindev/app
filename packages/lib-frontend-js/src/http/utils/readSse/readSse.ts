import {
  type ReadSseModel,
  type ReadSseParamsModel,
  type SseEventModel,
} from '@lib/frontend/http/utils/readSse/readSse.models';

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
export async function* readSse(stream: ReadSseParamsModel): ReadSseModel {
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
