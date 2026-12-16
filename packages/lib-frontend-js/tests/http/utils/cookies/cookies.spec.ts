import { cookies } from '@lib/frontend/http/utils/cookies/cookies';
import { withTest } from '@lib/shared/test/utils/withTest/withTest';

const { displayName } = withTest({ cookies });

describe(displayName, () => {
  test.todo('works');
});
