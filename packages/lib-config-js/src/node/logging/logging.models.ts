import { type LOGGING_LEVEL } from '@lib/shared/logging/logging.constants';
import { type LoggerOptions } from 'pino';

export type LoggingConfigModel = {
  level: LOGGING_LEVEL;

  context?(): Record<string, unknown>;

  onLog?(log: LogModel): void;
};

export type LogModel = {
  fields: Record<string, unknown>;
  level: number;
  message: string;
};

export type _LoggingConfigModel = LoggerOptions;
