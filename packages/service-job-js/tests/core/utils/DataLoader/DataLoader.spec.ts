import { withTest } from '@lib/shared/test/utils/withTest/withTest';
import { DataLoader } from '@service/job/data/utils/DataLoader/DataLoader';

const { displayName } = withTest({ DataLoader });

describe(displayName, () => {
  test.todo('works');
});
