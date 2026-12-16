import { useDevice } from '@lib/frontend/settings/hooks/useDevice/useDevice';
import { withTest } from '@lib/shared/test/utils/withTest/withTest';

const { displayName } = withTest({ useDevice });

describe(displayName, () => {
  test.todo('works');
});
