import { useUnmount } from '@lib/frontend/core/hooks/useUnmount/useUnmount';
import { withTest } from '@lib/shared/test/utils/withTest/withTest';

const { displayName } = withTest({ useUnmount });

describe(displayName, () => {
  test.todo('works');
});
