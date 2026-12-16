import { useWebsocket } from '@lib/frontend/http/hooks/useWebsocket/useWebsocket';
import { withTest } from '@lib/shared/test/utils/withTest/withTest';

const { displayName } = withTest({ useWebsocket });

describe(displayName, () => {
  test.todo('works');
});
