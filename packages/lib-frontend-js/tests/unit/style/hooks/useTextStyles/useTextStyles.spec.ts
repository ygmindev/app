import { useTextStyles } from '@lib/frontend/style/hooks/useTextStyles/useTextStyles';
import { withTest } from '@lib/shared/test/utils/withTest/withTest';

const { displayName } = withTest({ useTextStyles });

describe(displayName, () => {
  test.todo('works');
});
