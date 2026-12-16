import { initialize } from '@lib/backend/setup/utils/initialize/initialize';
import { withTest } from '@lib/shared/test/utils/withTest/withTest';

const { displayName } = withTest({ initialize });

describe(displayName, () => {
  test.todo('works');
});
