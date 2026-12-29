import { DATABASE_TYPE } from '@lib/backend/database/database.constants';
import { Database } from '@lib/backend/database/utils/Database/Database';
import {
  type StatusUpdateModel,
  type StatusUpdateParamsModel,
} from '@lib/backend/orchestrator/tasks/statusUpdate/statusUpdate.models';
import { buildTask } from '@lib/backend/orchestrator/utils/buildTask/buildTask';
import { LOG_MESSAGE_TYPE } from '@lib/model/logging/LogMessage/LogMessage.constants';
import { JOB_RESOURCE_NAME, JOB_STATUS } from '@lib/model/orchestrator/Job/Job.constants';
import { type JobModel } from '@lib/model/orchestrator/Job/Job.models';
import { Container } from '@lib/shared/core/utils/Container/Container';
import { logger } from '@lib/shared/logging/utils/Logger/Logger';

export const statusUpdate = buildTask<StatusUpdateParamsModel, StatusUpdateModel>({
  task: async ({ error, id, status }) => {
    await Container.get(Database, DATABASE_TYPE.MONGO)
      .getRepository<JobModel>({ name: JOB_RESOURCE_NAME })
      .update({ id, update: { status, ...(error ? { error } : {}) } });
    switch (status) {
      case JOB_STATUS.CANCELLED: {
        logger.warn({ process: id, type: LOG_MESSAGE_TYPE.CANCELLED }, status);
        break;
      }
      case JOB_STATUS.FAIL: {
        logger.fail({ process: id, type: LOG_MESSAGE_TYPE.FAIL }, error ?? status);
        break;
      }
      case JOB_STATUS.SUCCESS: {
        logger.success({ process: id, type: LOG_MESSAGE_TYPE.SUCCESS }, status);
        break;
      }
      default: {
        logger.info({ process: id }, status);
      }
    }
  },
});
