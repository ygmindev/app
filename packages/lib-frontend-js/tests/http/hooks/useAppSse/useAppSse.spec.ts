import { useGraphqlSse } from '@lib/frontend/http/hooks/useGraphqlSse/useGraphqlSse';
import { withTest } from '@lib/shared/test/utils/withTest/withTest';

const { displayName } = withTest({ useGraphqlSse });

describe(displayName, () => {
  test.todo('works');
});
