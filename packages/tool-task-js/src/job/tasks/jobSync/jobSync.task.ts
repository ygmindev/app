import { jobConfig } from '@lib/config/job/job';
import { logger } from '@lib/shared/logging/utils/Logger/Logger';
import { buildTask } from '@tool/task/core/utils/buildTask/buildTask';
import { JOB_SYNC } from '@tool/task/job/tasks/jobSync/jobSync.constants';
import {
  type JobSyncModel,
  type JobSyncParamsModel,
} from '@tool/task/job/tasks/jobSync/jobSync.models';
import { syncSchedule } from '@tool/task/job/utils/syncSchedule/syncSchedule';
import { readFileSync, writeFileSync } from 'node:fs';

export const jobSync = buildTask<JobSyncParamsModel, JobSyncModel>({
  description: 'Write the schedules in @lib/config/job to the jobs workflow.',

  name: JOB_SYNC,

  task: async () => {
    const { jobs, timezone, workflowPathname } = jobConfig.params();
    const content = readFileSync(workflowPathname, 'utf8');
    writeFileSync(workflowPathname, syncSchedule({ content, jobs, timezone }));
    logger.info(`${JOB_SYNC}: updated ${workflowPathname}`);
    return {};
  },
});
