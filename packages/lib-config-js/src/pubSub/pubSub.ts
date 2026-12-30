import { Environment } from '@lib/backend/environment/utils/Environment/Environment';
import { fromTemp } from '@lib/backend/file/utils/fromTemp/fromTemp';
import { pubSubConfig as configBase } from '@lib/config/pubSub/pubSub.base';
import { LOG_MESSAGE_RESOURCE_NAME } from '@lib/model/logging/LogMessage/LogMessage.constants';
import { Container } from '@lib/shared/core/utils/Container/Container';
import toNumber from 'lodash/toNumber';

export const pubSubConfig = configBase.extend(() => {
  const environment = Container.get(Environment);
  const { SERVER_PUBSUB_PRIVATE_KEY } = environment.variables;
  return {
    command: (config) => {
      let command = `nats-server -js`;
      config.retention && (command = `${command} -sd ${config.retention.dirname}`);
      config.host && (command = `${command} -a ${config.host}`);
      config.port && (command = `${command} -p ${config.port}`);
      return command;
    },

    host: environment.variables.SERVER_PUBSUB_HOST,

    port: environment.variables.SERVER_PUBSUB_PORT
      ? toNumber(environment.variables.SERVER_PUBSUB_PORT)
      : undefined,

    retention: {
      dirname: fromTemp('pubSub'),
      maxAge: 60 * 60 * 1000, // 1 hour
      maxRows: 1000,
      maxSize: 10 * 1e6, // 10MB
      name: LOG_MESSAGE_RESOURCE_NAME,
      nReplicas: 1,
      prefixes: [LOG_MESSAGE_RESOURCE_NAME],
    },

    // base64, so that the multi-line .creds file fits on one line
    secret: SERVER_PUBSUB_PRIVATE_KEY
      ? Buffer.from(SERVER_PUBSUB_PRIVATE_KEY, 'base64').toString()
      : undefined,
  };
});
