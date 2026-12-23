import { InvalidArgumentError } from '@lib/shared/core/errors/InvalidArgumentError/InvalidArgumentError';
import {
  type SelectJobsModel,
  type SelectJobsParamsModel,
} from '@tool/task/jobs/utils/selectJobs/selectJobs.models';

export const selectJobs = ({ jobs, names, schedule }: SelectJobsParamsModel): SelectJobsModel => {
  const namesF = (names ?? '')
    .split(',')
    .map((v) => v.trim())
    .filter(Boolean);
  const unknown = namesF.filter((name) => !jobs.some((job) => job.name === name));
  if (unknown.length) {
    const available = jobs.map(({ name }) => name).join(', ');
    throw new InvalidArgumentError(`unknown jobs: ${unknown.join(', ')} (available: ${available})`);
  }
  const selected = namesF.length
    ? jobs.filter(({ name }) => namesF.includes(name))
    : schedule
      ? jobs.filter(({ cron }) => cron === schedule)
      : jobs;
  if (!selected.length) {
    throw new InvalidArgumentError(
      schedule ? `no job is scheduled at "${schedule}"` : 'no jobs registered',
    );
  }
  return selected;
};
