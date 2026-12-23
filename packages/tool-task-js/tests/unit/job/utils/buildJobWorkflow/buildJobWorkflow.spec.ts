import { jobConfig } from '@lib/config/job/job';
import { withTest } from '@lib/shared/test/utils/withTest/withTest';
import { buildJobWorkflow } from '@tool/task/job/utils/buildJobWorkflow/buildJobWorkflow';
import uniq from 'lodash/uniq';
import { readFileSync } from 'node:fs';

const { displayName } = withTest({ buildJobWorkflow });

describe(displayName, () => {
  const job = { app: 'service_job', cron: '12 19 * * 1-5', name: 'a' };

  test('renders one schedule entry per distinct cron', () => {
    const jobs = [job, { ...job, name: 'b' }, { ...job, cron: '33 8 * * 1-5', name: 'c' }];
    const yaml = buildJobWorkflow({ jobs, timezone: 'America/New_York' });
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
    const { jobs, timezone, workflowPathname } = jobConfig.params();
    const content = readFileSync(workflowPathname, 'utf8');
    expect(buildJobWorkflow({ jobs, timezone })).toStrictEqual(content);
  });

  test('job names are unique', () => {
    const names = jobConfig.params().jobs.map(({ name }) => name);
    expect(uniq(names)).toStrictEqual(names);
  });
});
