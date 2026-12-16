import { useOwnResource } from '@lib/frontend/user/hooks/useOwnResource/useOwnResource';
import { withTest } from '@lib/shared/test/utils/withTest/withTest';

const { displayName } = withTest({ useOwnResource });

describe(displayName, () => {
  test.todo('works');
});
