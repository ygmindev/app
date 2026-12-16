import { useKeyPress } from '@lib/frontend/core/hooks/useKeyPress/useKeyPress';
import { withTest } from '@lib/shared/test/utils/withTest/withTest';

const { displayName } = withTest({ useKeyPress });

describe(displayName, () => {
  test.todo('works');
});
