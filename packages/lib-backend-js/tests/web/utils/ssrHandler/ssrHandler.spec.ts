import { ssrHandler } from '@lib/backend/web/utils/ssrHandler/ssrHandler';
import { withTest } from '@lib/shared/test/utils/withTest/withTest';

const { displayName } = withTest({ ssrHandler });

describe(displayName, () => {
  test.todo('works');
});
