import { withTest } from '@lib/shared/test/utils/withTest/withTest';
import { getDetail, getRunMeta, selectJobs } from '@tool/task/jobs/tasks/jobRun/jobRun.task';

const { displayName } = withTest({ selectJobs });

describe(displayName, () => {
  const evening = {
    app: 'service_a',
    command: 'run --jobs=evening',
    cron: '12 19 * * 1-5',
    name: 'evening',
  };
  const evening2 = {
    app: 'service_b',
    command: 'run --jobs=evening2',
    cron: '12 19 * * 1-5',
    name: 'evening2',
  };
  const morning = {
    app: 'service_a',
    command: 'run --jobs=morning',
    cron: '33 8 * * 1-5',
    name: 'morning',
  };
  const jobs = [evening, evening2, morning];

  test('selects every job on the schedule that fired', () => {
    expect(selectJobs({ jobs, schedule: evening.cron })).toStrictEqual([evening, evening2]);
  });

  test('selects by name, whatever the schedule', () => {
    const result = selectJobs({ jobs, names: 'morning, evening', schedule: '' });
    expect(result).toStrictEqual([evening, morning]);
  });

  test('rejects unknown names', () => {
    expect(() => selectJobs({ jobs, names: 'morning,nope' })).toThrow('unknown jobs: nope');
  });

  test('selects all jobs when both names and schedule are blank', () => {
    expect(selectJobs({ jobs, names: '', schedule: '' })).toStrictEqual(jobs);
  });

  test('rejects an unmatched schedule or empty registry', () => {
    expect(() => selectJobs({ jobs, schedule: '0 0 * * *' })).toThrow('no job is scheduled');
    expect(() => selectJobs({ jobs: [], names: '', schedule: '' })).toThrow('no jobs registered');
  });
});

const { displayName: detailName } = withTest({ getDetail });

describe(detailName, () => {
  test('uses the last non-empty line of the output', () => {
    expect(getDetail('step 1\nerror: boom\n\n  job treasury failed: timeout  \n\n')).toBe(
      'job treasury failed: timeout',
    );
  });

  test('is undefined when there is no output, and capped in length', () => {
    expect(getDetail('\n  \n')).toBeUndefined();
    expect(getDetail('x'.repeat(900))).toHaveLength(500);
  });
});

const { displayName: runMetaName } = withTest({ getRunMeta });

describe(runMetaName, () => {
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
