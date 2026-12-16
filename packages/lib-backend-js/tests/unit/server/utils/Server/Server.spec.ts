import { Server } from '@lib/backend/server/utils/Server/Server';
import { withTest } from '@lib/shared/test/utils/withTest/withTest';

const { displayName } = withTest({ Server });

describe(displayName, () => {
  test.todo('works');
});
