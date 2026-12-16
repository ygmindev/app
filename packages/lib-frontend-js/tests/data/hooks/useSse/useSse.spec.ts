import { useSse } from '@lib/frontend/http/hooks/useSse/useSse';
import { withTest } from '@lib/shared/test/utils/withTest/withTest';

const { displayName } = withTest({ useSse });

describe(displayName, () => {
  test.todo('works');
});
