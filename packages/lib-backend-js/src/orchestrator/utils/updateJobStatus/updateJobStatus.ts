import { DATABASE_TYPE } from '@lib/backend/database/database.constants';
import { Database } from '@lib/backend/database/utils/Database/Database';
import {
  type UpdateJobStatusModel,
  type UpdateJobStatusParamsModel,
} from '@lib/backend/orchestrator/utils/updateJobStatus/updateJobStatus.models';
import { JOB_RESOURCE_NAME } from '@lib/model/orchestrator/Job/Job.constants';
import { type JobModel } from '@lib/model/orchestrator/Job/Job.models';
import { Container } from '@lib/shared/core/utils/Container/Container';

export const updateJobStatus = async ({
  error,
  id,
  status,
}: UpdateJobStatusParamsModel): Promise<UpdateJobStatusModel> => {
  await Container.get(Database, DATABASE_TYPE.MONGO)
    .getRepository<JobModel>({ name: JOB_RESOURCE_NAME })
    .update({ id, update: { status, ...(error ? { error } : {}) } });
};
