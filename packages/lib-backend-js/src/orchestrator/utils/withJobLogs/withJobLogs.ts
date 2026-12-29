import { LocalStorage } from '@lib/backend/core/utils/LocalStorage/LocalStorage';
import { type TaskModel } from '@lib/backend/orchestrator/orchestrator.models';
import { type LogModel } from '@lib/config/node/logging/logging.models';
import { LOG_MESSAGE_RESOURCE_NAME } from '@lib/model/logging/LogMessage/LogMessage.constants';
import { type LogMessageModel } from '@lib/model/logging/LogMessage/LogMessage.models';
import { Container } from '@lib/shared/core/utils/Container/Container';
import { PubSub } from '@lib/shared/core/utils/PubSub/PubSub';
import { uid } from '@lib/shared/core/utils/uid/uid';
import pick from 'lodash/pick';

const publish = (id: string, { fields, level, message }: LogModel): void => {
  const pubSub = Container.get(PubSub);
  if (!pubSub.isConnected()) return;
  const log: Partial<LogMessageModel> = {
    ...(pick(fields, ['process', 'type']) as Partial<LogMessageModel>),
    _id: uid(),
    created: new Date(),
    level,
    message,
  };
  // leaves the context of the task: failing to publish is logged as well
  void Container.get(LocalStorage).run(async () =>
    pubSub.publish(LOG_MESSAGE_RESOURCE_NAME, log, [id]),
  );
};

/** publishes the logs emitted by a task under the id of its job */
export const withJobLogs = (task: TaskModel): TaskModel => {
  const taskF: TaskModel = async (params, context, signal) => {
    const id = context?.workflowId;
    return Container.get(LocalStorage).run(
      async () => task(params, context, signal),
      id ? { ns: id, onLog: (log) => publish(id, log) } : {},
    );
  };
  return Object.assign(taskF, { timeout: task.timeout });
};
