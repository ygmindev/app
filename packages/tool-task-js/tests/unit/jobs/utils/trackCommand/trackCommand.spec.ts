import { withTest } from '@lib/shared/test/utils/withTest/withTest';
import { getRunMeta, trackCommand } from '@tool/task/jobs/utils/trackCommand/trackCommand';

const { displayName } = withTest({ trackCommand });

describe(displayName, () => {
  test('links scheduled runs to their GitHub run', () => {
    expect(
      getRunMeta({
        GITHUB_EVENT_NAME: 'schedule',
        GITHUB_REPOSITORY: 'o/r',
        GITHUB_RUN_ID: '42',
        GITHUB_SERVER_URL: 'https://github.com',
      }),
    ).toStrictEqual({ runUrl: 'https://github.com/o/r/actions/runs/42', trigger: 'schedule' });
  });

  test('marks manual runs, and anything else as local', () => {
    expect(getRunMeta({ GITHUB_EVENT_NAME: 'workflow_dispatch' })).toEqual({ trigger: 'manual' });
    expect(getRunMeta({})).toEqual({ trigger: 'local' });
  });
});
