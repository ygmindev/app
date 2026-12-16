import { getPrice } from '@lib/shared/commerce/utils/getPrice/getPrice';
import { withTest } from '@lib/shared/test/utils/withTest/withTest';

const { displayName } = withTest({ getPrice });

describe(displayName, () => {
  test.todo('works');
});
