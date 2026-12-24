import { assertTestDatabase } from '@lib/backend/test/utils/assertTestDatabase/assertTestDatabase';
import { InvalidArgumentError } from '@lib/shared/core/errors/InvalidArgumentError/InvalidArgumentError';
import { withTest } from '@lib/shared/test/utils/withTest/withTest';

const { displayName } = withTest({ assertTestDatabase });

describe(displayName, () => {
  test.each(['mongodb://127.0.0.1:27017/', 'mongodb://localhost', 'mongodb://[::1]:27017'])(
    'allows %s',
    (uri) => {
      expect(() => assertTestDatabase(uri)).not.toThrow();
    },
  );

  test.each([
    undefined,
    'mongodb+srv://host.mongodb.net/',
    'mongodb://localhost.example.com/',
    'mongodb://127.0.0.1:27017,example.com:27017/',
    'mongodb://localhost:27017@example.com/',
  ])('rejects %s', (uri) => {
    expect(() => assertTestDatabase(uri)).toThrow(InvalidArgumentError);
  });

  test('does not expose credentials', () => {
    expect(() => assertTestDatabase('mongodb+srv://user:secret@host.net/')).toThrow(
      expect.objectContaining({
        message: expect.not.stringContaining('secret') as string,
      }) as Error,
    );
  });
});
