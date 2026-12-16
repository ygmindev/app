import { useIsMounted } from '@lib/frontend/core/hooks/useIsMounted/useIsMounted';
import { withTest } from '@lib/shared/test/utils/withTest/withTest';

const { displayName } = withTest({ useIsMounted });

describe(displayName, () => {
  test.todo('works');
});
