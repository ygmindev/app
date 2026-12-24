import {
  type AssertTestDatabaseModel,
  type AssertTestDatabaseParamsModel,
} from '@lib/backend/test/utils/assertTestDatabase/assertTestDatabase.models';
import { BOOLEAN_STRING } from '@lib/shared/core/core.constants';
import { InvalidArgumentError } from '@lib/shared/core/errors/InvalidArgumentError/InvalidArgumentError';
import { redactUri } from '@lib/shared/http/utils/redactUri/redactUri';

const LOCAL_URI = /^mongodb:\/\/(127\.0\.0\.1|localhost|\[::1\])(:\d+)?(\/|\?|$)/;

// Specs write and delete data, so under Jest they may only reach a local database. End-to-end
// tests are exempt because they have to share the database of the running app.
export const assertTestDatabase = (uri: AssertTestDatabaseParamsModel): AssertTestDatabaseModel => {
  const isSpec = !!process.env.JEST_WORKER_ID && process.env.TEST_IS_ETE !== BOOLEAN_STRING.TRUE;
  if (isSpec && !LOCAL_URI.test(uri ?? '')) {
    throw new InvalidArgumentError(`tests need a local database, got ${redactUri(uri)}`);
  }
};
