import { useGraphQlWebsocket } from '@lib/frontend/data/hooks/useGraphQlWebsocket/useGraphQlWebsocket';
import { withTest } from '@lib/shared/test/utils/withTest/withTest';

const { displayName } = withTest({ useGraphQlWebsocket });

describe(displayName, () => {
  test.todo('works');
});
