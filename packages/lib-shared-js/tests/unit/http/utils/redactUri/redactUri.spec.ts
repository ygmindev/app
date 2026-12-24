import { redactUri } from '@lib/shared/http/utils/redactUri/redactUri';
import { withTest } from '@lib/shared/test/utils/withTest/withTest';

const { displayName } = withTest({ redactUri });

describe(displayName, () => {
  test('removes credentials', () => {
    expect(redactUri('mongodb+srv://user:secret@host.net/?appName=App')).toStrictEqual(
      'mongodb+srv://***@host.net/?appName=App',
    );
  });

  test('removes credentials with unescaped characters', () => {
    expect(redactUri('mongodb://user:se@c/ret@host.net/db')).toStrictEqual(
      'mongodb://***@host.net/db',
    );
  });

  test('keeps uri without credentials', () => {
    expect(redactUri('mongodb://127.0.0.1:27017/db')).toStrictEqual('mongodb://127.0.0.1:27017/db');
    expect(redactUri(undefined)).toStrictEqual('');
  });
});
