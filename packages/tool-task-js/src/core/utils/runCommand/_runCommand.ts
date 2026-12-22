import {
  type _RunCommandModel,
  type _RunCommandParamsModel,
} from '@tool/task/core/utils/runCommand/_runCommand.models';
import { execa } from 'execa';

export const _runCommand = async ({
  args = [],
  command,
  env,
  input,
  isEnvIsolated = false,
  isSilent = false,
  root,
  timeout,
}: _RunCommandParamsModel): Promise<_RunCommandModel> => {
  const stdio: Array<'inherit' | 'pipe'> = isSilent ? ['pipe'] : ['inherit', 'pipe'];
  const { all, failed, message, stdout, timedOut } = await execa(command, args, {
    all: true,
    cwd: root,
    env,
    extendEnv: !isEnvIsolated,
    input: input ?? '',
    reject: false,
    stderr: stdio,
    stdout: stdio,
    timeout,
  });
  return {
    isSuccess: !failed,
    isTimedOut: timedOut,
    output: String(all || (failed ? message : '')),
    stdout: String(stdout ?? ''),
  };
};
