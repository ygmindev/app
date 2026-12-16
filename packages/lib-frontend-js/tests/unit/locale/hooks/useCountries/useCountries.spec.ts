import { useCountries } from '@lib/frontend/locale/hooks/useCountries/useCountries';
import { withTest } from '@lib/shared/test/utils/withTest/withTest';

const { displayName } = withTest({ useCountries });

describe(displayName, () => {
  test.todo('works');
});
