import { _runCommand } from '@tool/task/core/utils/runCommand/_runCommand';
import {
  type RunCommandModel,
  type RunCommandParamsModel,
} from '@tool/task/core/utils/runCommand/runCommand.models';

/**
 * Runs a binary with an argument array and no shell, so untrusted values (issue text, titles)
 * cannot be interpreted as commands. Resolves on failure too: check `isSuccess`.
 */
export const runCommand = async (params: RunCommandParamsModel): Promise<RunCommandModel> =>
  _runCommand(params);
