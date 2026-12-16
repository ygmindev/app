import { useAsync } from '@lib/frontend/core/hooks/useAsync/useAsync';
import { withTest } from '@lib/shared/test/utils/withTest/withTest';

const { displayName } = withTest({ useAsync });

describe(displayName, () => {
  test.todo('works');
});
