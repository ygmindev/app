import { useAuth } from '@lib/frontend/auth/hooks/useAuth/useAuth';
import { withTest } from '@lib/shared/test/utils/withTest/withTest';

const { displayName } = withTest({ useAuth });

describe(displayName, () => {
  test.todo('works');
});
