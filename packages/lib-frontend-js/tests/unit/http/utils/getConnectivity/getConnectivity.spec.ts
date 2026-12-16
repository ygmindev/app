import { getConnectivity } from '@lib/frontend/http/utils/getConnectivity/getConnectivity';
import { withTest } from '@lib/shared/test/utils/withTest/withTest';

const { displayName } = withTest({ getConnectivity });

describe(displayName, () => {
  test.todo('works');
});
