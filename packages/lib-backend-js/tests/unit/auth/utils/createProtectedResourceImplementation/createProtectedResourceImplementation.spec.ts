import { createProtectedResoureImplementation } from '@lib/backend/resource/utils/createProtectedResourceImplementation/createProtectedResourceImplementation';
import { withTest } from '@lib/shared/test/utils/withTest/withTest';

const { displayName } = withTest({ createProtectedResoureImplementation });

describe(displayName, () => {
  test.todo('works');
});
