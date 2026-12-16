import { useStatic } from '@lib/frontend/data/hooks/useStatic/useStatic';
import { withTest } from '@lib/shared/test/utils/withTest/withTest';

const { displayName } = withTest({ useStatic });

describe(displayName, () => {
  test.todo('works');
});
