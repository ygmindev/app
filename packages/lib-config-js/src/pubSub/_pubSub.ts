import { type _PubSubConfigModel, type PubSubConfigModel } from '@lib/config/pubSub/pubSub.models';
import { credsAuthenticator } from 'nats';

export const _pubSub = ({
  host,
  port,
  retry,
  retryInterval,
  secret,
  timeout,
}: PubSubConfigModel): _PubSubConfigModel => {
  const config: _PubSubConfigModel = {
    maxReconnectAttempts: retry,
    reconnectTimeWait: retryInterval,
    timeout,
  };
  host ? (config.servers = [port ? `${host}:${port}` : host]) : port && (config.port = port);
  secret && (config.authenticator = credsAuthenticator(new TextEncoder().encode(secret)));
  return config;
};
