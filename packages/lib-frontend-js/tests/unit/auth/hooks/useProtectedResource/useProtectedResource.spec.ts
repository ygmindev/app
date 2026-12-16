import { useResource } from '@lib/frontend/resource/hooks/useResource/useResource';
import { withTest } from '@lib/shared/test/utils/withTest/withTest';

const { displayName } = withTest({ useResource });

describe(displayName, () => {
  test.todo('works');
});
