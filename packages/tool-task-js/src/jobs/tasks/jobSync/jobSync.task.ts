import { jobsConfig } from '@lib/config/jobs/jobs';
import { logger } from '@lib/shared/logging/utils/Logger/Logger';
import { buildTask } from '@tool/task/core/utils/buildTask/buildTask';
import { JOB_SYNC } from '@tool/task/jobs/tasks/jobSync/jobSync.constants';
import {
  type JobSyncModel,
  type JobSyncParamsModel,
} from '@tool/task/jobs/tasks/jobSync/jobSync.models';
import { writeFileSync } from 'node:fs';

export const jobSync = buildTask<JobSyncParamsModel, JobSyncModel>({
  description: 'Generate the jobs workflow from @lib/config/jobs.',

  name: JOB_SYNC,

  task: async () => {
    const { workflowPathname } = jobsConfig.params();
    writeFileSync(workflowPathname, jobsConfig.config().toString({ lineWidth: 0 }));
    logger.info(`${JOB_SYNC}: updated ${workflowPathname}`);
    return {};
  },
});
