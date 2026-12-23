import { withTest } from '@lib/shared/test/utils/withTest/withTest';
import { selectJobs, toCommands } from '@tool/task/jobs/tasks/jobRun/jobRun.task';

const { displayName } = withTest({ selectJobs });

describe(displayName, () => {
  const evening = {
    app: 'service_a',
    command: 'run --jobs={jobs}',
    cron: '12 19 * * 1-5',
    name: 'evening',
  };
  const evening2 = {
    app: 'service_b',
    command: 'run --jobs={jobs}',
    cron: '12 19 * * 1-5',
    name: 'evening2',
  };
  const morning = {
    app: 'service_a',
    command: 'run --jobs={jobs}',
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

  test('jobs with the same app and {jobs} command share one process', () => {
    expect(toCommands([...jobs, { ...evening, name: 'late' }])).toStrictEqual([
      {
        app: 'service_a',
        command: 'run --jobs=evening,morning,late',
        names: 'evening,morning,late',
      },
      { app: 'service_b', command: 'run --jobs=evening2', names: 'evening2' },
    ]);
  });

  test('commands without {jobs} run once per job', () => {
    const plain = { command: 'echo hi', cron: '0 9 * * 1' };
    expect(
      toCommands([
        { ...plain, name: 'a' },
        { ...plain, name: 'b' },
      ]),
    ).toStrictEqual([
      { app: undefined, command: 'echo hi', names: 'a' },
      { app: undefined, command: 'echo hi', names: 'b' },
    ]);
  });
});
