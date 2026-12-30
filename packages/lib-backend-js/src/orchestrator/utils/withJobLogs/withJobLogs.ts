import { LocalStorage } from '@lib/backend/core/utils/LocalStorage/LocalStorage';
import { DATABASE_TYPE } from '@lib/backend/database/database.constants';
import { Database } from '@lib/backend/database/utils/Database/Database';
import { type TaskModel } from '@lib/backend/orchestrator/orchestrator.models';
import { type LogModel } from '@lib/config/node/logging/logging.models';
import { LOG_MESSAGE_RESOURCE_NAME } from '@lib/model/logging/LogMessage/LogMessage.constants';
import { type LogMessageModel } from '@lib/model/logging/LogMessage/LogMessage.models';
import { JOB_RESOURCE_NAME } from '@lib/model/orchestrator/Job/Job.constants';
import { type JobModel } from '@lib/model/orchestrator/Job/Job.models';
import { Container } from '@lib/shared/core/utils/Container/Container';
import { PubSub } from '@lib/shared/core/utils/PubSub/PubSub';
import { uid } from '@lib/shared/core/utils/uid/uid';
import { logger } from '@lib/shared/logging/utils/Logger/Logger';
import pick from 'lodash/pick';
import { ObjectId, type PushOperator } from 'mongodb';

const toLogMessage = ({ fields, level, message }: LogModel): Partial<LogMessageModel> => ({
  ...(pick(fields, ['process', 'type']) as Partial<LogMessageModel>),
  _id: uid(),
  created: new Date(),
  level,
  message,
});

const publishLog = (id: string, log: Partial<LogMessageModel>): void => {
  const pubSub = Container.get(PubSub);
  if (!pubSub.isConnected()) return;
  void Container.get(LocalStorage).run(async () =>
    pubSub.publish(LOG_MESSAGE_RESOURCE_NAME, log, [id]),
  );
};

const saveLogs = async (id: string, logs: Array<Partial<LogMessageModel>>): Promise<void> => {
  if (!logs.length) return;
  try {
    await Container.get(Database, DATABASE_TYPE.MONGO)
      .getRepository({ name: JOB_RESOURCE_NAME })
      .collection()
      .updateOne(
        { _id: new ObjectId(id) },
        { $push: { logs: { $each: logs } } as PushOperator<JobModel> },
      );
  } catch (e) {
    logger.error(e as Error);
  }
};

export const withJobLogs = (task: TaskModel): TaskModel => {
  const taskF: TaskModel = async (params, context, signal) => {
    const id = context?.workflowId;
    if (!id) return task(params, context, signal);
    const logs: Array<Partial<LogMessageModel>> = [];
    try {
      return await Container.get(LocalStorage).run(async () => task(params, context, signal), {
        ns: id,
        onLog: (log) => {
          const logF = toLogMessage(log);
          logs.push(logF);
          publishLog(id, logF);
        },
      });
    } finally {
      await Container.get(LocalStorage).run(async () => saveLogs(id, logs));
    }
  };
  return Object.assign(taskF, { timeout: task.timeout });
};
