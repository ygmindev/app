import { formatGraphqlError } from '@lib/backend/http/utils/formatGraphqlError/formatGraphqlError';
import { withTest } from '@lib/shared/test/utils/withTest/withTest';

const { displayName } = withTest({ formatGraphqlError });

describe(displayName, () => {
  test.todo('works');
});
