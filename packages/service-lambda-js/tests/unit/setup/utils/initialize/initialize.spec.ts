import { withTest } from '@lib/shared/test/utils/withTest/withTest';
import { initialize } from '@service/lambda/setup/utils/initialize/initialize';

const { displayName } = withTest({ initialize });

describe(displayName, () => {
  test.todo('works');
});
