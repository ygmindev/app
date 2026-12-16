import { fromGlobs } from '@lib/backend/file/utils/fromGlobs/fromGlobs';
import { NotFoundError } from '@lib/shared/core/errors/NotFoundError/NotFoundError';
import { mapSequence } from '@lib/shared/core/utils/mapSequence/mapSequence';
import { ENVIRONMENT } from '@lib/shared/environment/environment.constants';
import { appPrompt } from '@tool/task/core/utils/appPrompt/appPrompt';
import { buildTask } from '@tool/task/core/utils/buildTask/buildTask';
import { execute } from '@tool/task/core/utils/execute/execute';
import { prompt } from '@tool/task/core/utils/prompt/prompt';
import {
  RUN_PYTHON,
  RUN_PYTHON_ENTRYPOINT,
  RUN_PYTHON_SCRIPT_EXCLUDE,
  RUN_PYTHON_SCRIPT_PATTERNS,
} from '@tool/task/python/tasks/runPython/runPython.constants';
import {
  type RunPythonModel,
  type RunPythonParamsModel,
} from '@tool/task/python/tasks/runPython/runPython.models';
import isString from 'lodash/isString';

const selectScript = async (root?: string, app?: string): Promise<string> => {
  const [entrypoint] = fromGlobs([RUN_PYTHON_ENTRYPOINT], { root });
  if (entrypoint) return entrypoint;
  const scripts = fromGlobs(RUN_PYTHON_SCRIPT_PATTERNS, {
    exclude: RUN_PYTHON_SCRIPT_EXCLUDE,
    root,
  }).sort();
  if (!scripts.length) throw new NotFoundError(`python script in ${app ?? root}`);
  const { pathname } = await prompt<{ pathname: string }>([
    { key: 'pathname', options: scripts.map((id) => ({ id })) },
  ]);
  return pathname;
};

export const runPython = buildTask<RunPythonParamsModel, RunPythonModel>({
  context: {
    environment: ENVIRONMENT.DEVELOPMENT,
  },

  name: RUN_PYTHON,

  prompts: [appPrompt({ patterns: [/^.*-py$/] })],

  task: async ({ pathname, patterns }, context) => {
    if (patterns) {
      const pathnames = fromGlobs(
        isString(patterns) ? patterns.split(',').map((v) => v.trim()) : patterns,
        { root: context?.root },
      );
      await mapSequence(
        pathnames.map(
          (v) => async () => runPython({ app: context?.app ?? '', pathname: v }, context),
        ),
      );
    } else {
      const script = pathname ?? (await selectScript(context?.root, context?.app));
      await execute({ command: `PYTHONUNBUFFERED=1 uv run python ${script}` });
    }
  },
});
