import { _useSse } from '@lib/frontend/http/hooks/useSse/_useSse';
import { withTest } from '@lib/shared/test/utils/withTest/withTest';
import { renderHook, waitFor } from '@testing-library/react';
import { ReadableStream } from 'stream/web';
import { TextEncoder } from 'util';

// `uri` and `http.constants` import each other, and loading `uri` first crashes on `APP_URI`
jest.mock('@lib/shared/http/utils/uri/uri', () => ({ uri: () => 'http://127.0.0.1:4000/api' }));

const { displayName } = withTest({ _useSse });

// a response body that delivers the bytes in chunks of `size`, so that events are split
const body = (value: string, size: number): ReadableStream<Uint8Array> => {
  const bytes = new TextEncoder().encode(value);
  return new ReadableStream({
    start: (controller) => {
      for (let i = 0; i < bytes.length; i += size) controller.enqueue(bytes.slice(i, i + size));
      controller.close();
    },
  });
};

describe(displayName, () => {
  const fetchMock = jest.fn();

  beforeAll(() => {
    Object.assign(globalThis, { fetch: fetchMock });
  });

  beforeEach(() => {
    fetchMock.mockReset();
  });

  test.each([1, 3, 1000])('reads events split in chunks of %d bytes', async (size) => {
    // `done` ends the stream and is not handed to a handler
    const value =
      ':\n\nevent: next\ndata: {"a":"é"}\n\ndata: [1,\r\ndata: 2]\r\n\r\nevent: done\n\n';
    fetchMock.mockResolvedValue({ body: body(value, size), ok: true, status: 200 });

    const events: Array<[string, unknown]> = [];
    const onError = jest.fn();
    renderHook(() =>
      _useSse({
        handlers: {
          done: () => events.push(['done', null]),
          message: (data) => events.push(['message', data]),
          next: (data) => events.push(['next', data]),
        },
        isActive: true,
        onError,
        uri: { host: 'http://127.0.0.1', pathname: 'api/graphql', port: 4000 },
      }),
    );

    await waitFor(() => expect(events).toHaveLength(2));
    expect(events).toEqual([
      ['next', { a: 'é' }],
      ['message', [1, 2]],
    ]);
    expect(onError).not.toHaveBeenCalled();
  });

  test('reports a refused stream as an error', async () => {
    fetchMock.mockResolvedValue({ body: null, ok: false, status: 401 });

    const onError = jest.fn();
    renderHook(() =>
      _useSse({
        isActive: true,
        onError,
        uri: { host: 'http://127.0.0.1', pathname: 'api/graphql', port: 4000 },
      }),
    );

    await waitFor(() => expect(onError).toHaveBeenCalledTimes(1));
    expect(onError).toHaveBeenCalledWith(new Error('failed to open the stream: 401'));
  });
});
