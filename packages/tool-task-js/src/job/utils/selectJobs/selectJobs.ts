import { InvalidArgumentError } from '@lib/shared/core/errors/InvalidArgumentError/InvalidArgumentError';
import {
  type SelectJobsModel,
  type SelectJobsParamsModel,
} from '@tool/task/job/utils/selectJobs/selectJobs.models';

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
  const selected = jobs.filter(({ cron, name }) =>
    namesF.length ? namesF.includes(name) : cron === schedule,
  );
  if (!selected.length) {
    throw new InvalidArgumentError(
      schedule ? `no job is scheduled at "${schedule}"` : 'jobs or schedule is required',
    );
  }
  return selected;
};
