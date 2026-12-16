import { useContainer } from '@lib/frontend/core/hooks/useContainer/useContainer';
import { withTest } from '@lib/shared/test/utils/withTest/withTest';

const { displayName } = withTest({ useContainer });

describe(displayName, () => {
  test.todo('works');
});
