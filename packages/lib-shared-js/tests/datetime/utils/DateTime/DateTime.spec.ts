import { DateTime } from '@lib/shared/datetime/utils/DateTime/DateTime';
import { DATETIME_FORMAT } from '@lib/shared/datetime/utils/DateTime/DateTime.constants';
import { withTest } from '@lib/shared/test/utils/withTest/withTest';

const { displayName } = withTest({ DateTime });

describe(displayName, () => {
  test('formats in the given time zone', () => {
    const date = new DateTime(new Date('2026-12-25T22:02:42.636Z'));
    expect(date.format(DATETIME_FORMAT.DATE_HOUR_MINUTE, { tz: 'America/New_York' })).toBe(
      'Dec 25, 2026 5:02 PM',
    );
    expect(date.format(DATETIME_FORMAT.DATE_HOUR_MINUTE, { tz: 'UTC' })).toBe(
      'Dec 25, 2026 10:02 PM',
    );
  });
});
