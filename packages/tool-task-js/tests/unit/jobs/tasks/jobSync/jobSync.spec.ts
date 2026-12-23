import { _jobs } from '@lib/config/jobs/_jobs';
import { jobsConfig } from '@lib/config/jobs/jobs';
import { withTest } from '@lib/shared/test/utils/withTest/withTest';
import uniq from 'lodash/uniq';
import { readFileSync } from 'node:fs';

const { displayName } = withTest({ _jobs });

describe(displayName, () => {
  const job = { app: 'service_job', command: 'run', cron: '12 19 * * 1-5', name: 'a' };

  test('renders one schedule entry per distinct cron', () => {
    const jobs = [job, { ...job, name: 'b' }, { ...job, cron: '33 8 * * 1-5', name: 'c' }];
    const yaml = _jobs({ jobs, timezone: 'America/New_York', workflowPathname: '' }).toString({
      lineWidth: 0,
    });
    expect(yaml).toContain(
      [
        '  schedule:',
        "    - cron: '12 19 * * 1-5'",
        '      timezone: America/New_York',
        "    - cron: '33 8 * * 1-5'",
        '      timezone: America/New_York',
      ].join('\n'),
    );
  });

  // if this fails, run `pnpm run run jobSync`
  test('the jobs workflow matches the config', () => {
    const { workflowPathname } = jobsConfig.params();
    const content = readFileSync(workflowPathname, 'utf8');
    expect(jobsConfig.config().toString({ lineWidth: 0 })).toStrictEqual(content);
  });

  test('job names are unique', () => {
    const names = jobsConfig.params().jobs.map(({ name }) => name);
    expect(uniq(names)).toStrictEqual(names);
  });
});
