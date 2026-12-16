import { useRootContext } from '@lib/frontend/root/hooks/useRootContext/useRootContext';
import { withTest } from '@lib/shared/test/utils/withTest/withTest';

const { displayName } = withTest({ useRootContext });

describe(displayName, () => {
  test.todo('works');
});
