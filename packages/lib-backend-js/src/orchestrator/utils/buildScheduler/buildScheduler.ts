import { DATABASE_TYPE } from '@lib/backend/database/database.constants';
import { Database } from '@lib/backend/database/utils/Database/Database';
import { _buildScheduler } from '@lib/backend/orchestrator/utils/buildScheduler/_buildScheduler';
import { type _BuildSchedulerModel } from '@lib/backend/orchestrator/utils/buildScheduler/_buildScheduler.models';
import { type ScheduleModel } from '@lib/backend/orchestrator/utils/buildScheduler/buildScheduler.models';
import { JOB_RESOURCE_NAME, JOB_STATUS, JOB_TYPE } from '@lib/model/orchestrator/Job/Job.constants';
import { type JobModel } from '@lib/model/orchestrator/Job/Job.models';
import { Container } from '@lib/shared/core/utils/Container/Container';
import toString from 'lodash/toString';

const createJob = async (workflow: string): Promise<string> => {
  const { result } = await Container.get(Database, DATABASE_TYPE.MONGO)
    .getRepository<JobModel>({ name: JOB_RESOURCE_NAME })
    .create({ form: { name: workflow, status: JOB_STATUS.STARTED, type: JOB_TYPE.WORKFLOW } });
  if (!result?._id) throw new Error(`could not create a job for ${workflow}`);
  return toString(result._id);
};

export const buildScheduler = (schedules: Array<ScheduleModel>): _BuildSchedulerModel =>
  _buildScheduler({ createJob, schedules });
