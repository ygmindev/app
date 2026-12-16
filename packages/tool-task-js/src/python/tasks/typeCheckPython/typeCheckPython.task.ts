import { fromRoot } from '@lib/backend/file/utils/fromRoot/fromRoot';
import { buildTask } from '@tool/task/core/utils/buildTask/buildTask';
import { execute } from '@tool/task/core/utils/execute/execute';
import { TYPE_CHECK_PYTHON } from '@tool/task/python/tasks/typeCheckPython/typeCheckPython.constants';
import {
  type TypeCheckPythonModel,
  type TypeCheckPythonParamsModel,
} from '@tool/task/python/tasks/typeCheckPython/typeCheckPython.models';

export const typeCheckPython = buildTask<TypeCheckPythonParamsModel, TypeCheckPythonModel>({
  description: 'Type-check Python packages with ty via uv; pass --files=a.py,b.py or --app=<pkg>.',

  name: TYPE_CHECK_PYTHON,

  prompts: [
    { isOptional: true, key: 'app' },
    { isOptional: true, key: 'files' },
  ],

  task: async ({ files }, context) => {
    const fileList = files
      ? files
          .split(',')
          .map((v) => v.trim())
          .filter(Boolean)
      : undefined;
    const targets = fileList?.length
      ? fileList.map((v) => `"${v}"`).join(' ')
      : context?.app
        ? `"${context.root}/src"`
        : 'packages/*-py/src';
    await execute({
      command: `uv run ty check --force-exclude ${targets}`,
      root: fromRoot(),
    });
    return {};
  },
});
