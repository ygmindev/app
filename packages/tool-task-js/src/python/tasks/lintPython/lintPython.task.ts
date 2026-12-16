import { fromRoot } from '@lib/backend/file/utils/fromRoot/fromRoot';
import { lintConfig } from '@lib/config/python/lint/lint';
import { buildTask } from '@tool/task/core/utils/buildTask/buildTask';
import { execute } from '@tool/task/core/utils/execute/execute';
import { LINT_PYTHON } from '@tool/task/python/tasks/lintPython/lintPython.constants';
import {
  type LintPythonModel,
  type LintPythonParamsModel,
} from '@tool/task/python/tasks/lintPython/lintPython.models';

export const lintPython = buildTask<LintPythonParamsModel, LintPythonModel>({
  description:
    'Ruff check + format via uv; pass --files=a.py,b.py and --isFix=false to only check.',

  name: LINT_PYTHON,

  prompts: [
    { isOptional: true, key: 'app' },
    { isOptional: true, key: 'files' },
  ],

  task: async ({ files, isFix = true }, context) => {
    const { command, includeDirs } = lintConfig.params();
    const fileList = files
      ? files
          .split(',')
          .map((v) => v.trim())
          .filter(Boolean)
      : undefined;
    const targets = fileList?.length
      ? fileList
      : context?.app
        ? includeDirs
        : [fromRoot('packages')];
    await execute({
      command: command({ files: targets, includeDirs, isFix }),
      root: context?.root ?? fromRoot(),
    });
    return {};
  },
});
