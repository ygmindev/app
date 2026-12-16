import { useOAuth } from '@lib/frontend/auth/hooks/useOAuth/useOAuth';
import { withTest } from '@lib/shared/test/utils/withTest/withTest';

const { displayName } = withTest({ useOAuth });

describe(displayName, () => {
  test.todo('works');
});
