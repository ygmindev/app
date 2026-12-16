import { useQueryContext } from '@lib/frontend/data/hooks/useQueryContext/useQueryContext';
import { withTest } from '@lib/shared/test/utils/withTest/withTest';

const { displayName } = withTest({ useQueryContext });

describe(displayName, () => {
  test.todo('works');
});
