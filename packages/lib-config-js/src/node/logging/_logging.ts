import {
  type _LoggingConfigModel,
  type LoggingConfigModel,
  type LogModel,
} from '@lib/config/node/logging/logging.models';
import isPlainObject from 'lodash/isPlainObject';

const toLog = (level: number, args: Array<unknown>): LogModel => {
  const [first, ...rest] = args;
  const isFields = isPlainObject(first);
  return {
    fields: isFields ? (first as Record<string, unknown>) : {},
    level,
    message: (isFields ? rest : args)
      .map((v) => (v instanceof Error ? v.message : String(v)))
      .join(' '),
  };
};

export const _logging = ({ context, level, onLog }: LoggingConfigModel): _LoggingConfigModel => ({
  hooks: onLog && {
    logMethod(args, method, levelF) {
      method.apply(this, args);
      onLog(toLog(levelF, args));
    },
  },

  level,

  mixin: context,

  transport:
    process.env.NODE_ENV !== 'production'
      ? {
          targets: [
            {
              options: { colorize: true, destination: 1 },
              target: 'pino-pretty',
            },
          ],
        }
      : undefined,
});
