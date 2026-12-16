import { withRoot } from '@lib/backend/resource/utils/withRoot/withRoot';
import { withTest } from '@lib/shared/test/utils/withTest/withTest';

const { displayName } = withTest({ withRoot });

describe(displayName, () => {
  test.todo('works');
});
