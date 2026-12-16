import { useDebounce } from '@lib/frontend/core/utils/useDebounce/useDebounce';
import { withTest } from '@lib/shared/test/utils/withTest/withTest';

const { displayName } = withTest({ useDebounce });

describe(displayName, () => {
  test.todo('works');
});
