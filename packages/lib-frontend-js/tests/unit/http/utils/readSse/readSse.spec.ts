import { readSse } from '@lib/frontend/http/utils/readSse/readSse';
import { type SseEventModel } from '@lib/frontend/http/utils/readSse/readSse.models';
import { withTest } from '@lib/shared/test/utils/withTest/withTest';
import { ReadableStream } from 'stream/web';
import { TextDecoder, TextEncoder } from 'util';

const { displayName } = withTest({ readSse });

const read = async (value: string, size: number): Promise<Array<SseEventModel>> => {
  const bytes = new TextEncoder().encode(value);
  const stream = new ReadableStream({
    start: (controller) => {
      for (let i = 0; i < bytes.length; i += size) controller.enqueue(bytes.slice(i, i + size));
      controller.close();
    },
  });
  const events: Array<SseEventModel> = [];
  for await (const v of readSse(stream as unknown as globalThis.ReadableStream<Uint8Array>)) {
    events.push(v);
  }
  return events;
};

describe(displayName, () => {
  beforeAll(() => {
    Object.assign(globalThis, { TextDecoder });
  });

  test.each([1, 3, 1000])('reads events split in chunks of %d bytes', async (size) => {
    const value = ':\n\nevent: next\ndata: {"a":"é"}\n\ndata: 1\r\ndata: 2\r\n\r\nevent: done\n\n';
    expect(await read(value, size)).toEqual([
      { data: '{"a":"é"}', event: 'next' },
      { data: '1\n2', event: 'message' },
      { data: '', event: 'done' },
    ]);
  });
});
