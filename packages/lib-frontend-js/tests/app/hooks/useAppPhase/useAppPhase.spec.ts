import { useAppPhase } from '@lib/frontend/app/hooks/useAppPhase/useAppPhase';
import { withTest } from '@lib/shared/test/utils/withTest/withTest';

const { displayName } = withTest({ useAppPhase });

describe(displayName, () => {
  test.todo('works');
});
