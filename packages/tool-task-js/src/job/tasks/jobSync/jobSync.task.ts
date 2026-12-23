import { jobConfig } from '@lib/config/job/job';
import { logger } from '@lib/shared/logging/utils/Logger/Logger';
import { buildTask } from '@tool/task/core/utils/buildTask/buildTask';
import { JOB_SYNC } from '@tool/task/job/tasks/jobSync/jobSync.constants';
import {
  type JobSyncModel,
  type JobSyncParamsModel,
} from '@tool/task/job/tasks/jobSync/jobSync.models';
import { buildJobWorkflow } from '@tool/task/job/utils/buildJobWorkflow/buildJobWorkflow';
import { writeFileSync } from 'node:fs';

export const jobSync = buildTask<JobSyncParamsModel, JobSyncModel>({
  description: 'Generate the jobs workflow from @lib/config/job.',

  name: JOB_SYNC,

  task: async () => {
    const { jobs, timezone, workflowPathname } = jobConfig.params();
    writeFileSync(workflowPathname, buildJobWorkflow({ jobs, timezone }));
    logger.info(`${JOB_SYNC}: updated ${workflowPathname}`);
    return {};
  },
});
