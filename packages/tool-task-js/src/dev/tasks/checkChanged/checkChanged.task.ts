import { fromRoot } from '@lib/backend/file/utils/fromRoot/fromRoot';
import { logger } from '@lib/shared/logging/utils/Logger/Logger';
import { buildTask } from '@tool/task/core/utils/buildTask/buildTask';
import { execute } from '@tool/task/core/utils/execute/execute';
import { CHECK_CHANGED } from '@tool/task/dev/tasks/checkChanged/checkChanged.constants';
import {
  type CheckChangedModel,
  type CheckChangedParamsModel,
} from '@tool/task/dev/tasks/checkChanged/checkChanged.models';
import { lint } from '@tool/task/node/tasks/lint/lint.task';
import { test } from '@tool/task/node/tasks/test/test.task';
import { typeCheck } from '@tool/task/node/tasks/typeCheck/typeCheck.task';
import { lintPython } from '@tool/task/python/tasks/lintPython/lintPython.task';
import { typeCheckPython } from '@tool/task/python/tasks/typeCheckPython/typeCheckPython.task';
import { execSync } from 'child_process';
import { existsSync, readdirSync } from 'fs';
import { basename, resolve } from 'path';

const JS_GLOBAL =
  /^(package\.json|pnpm-lock\.yaml|pnpm-workspace\.yaml|tsconfig.*\.json|\.prettierrc.*|eslint\.config\..+)$/;
const PY_GLOBAL = /^(pyproject\.toml|uv\.lock|\.python-version)$/;

const getChangedFiles = (root: string, base?: string): Array<string> => {
  const run = (cmd: string): Array<string> =>
    execSync(cmd, { cwd: root, encoding: 'utf8' }).split('\n').filter(Boolean);
  const files = new Set([
    ...run('git diff --name-only --diff-filter=d HEAD'),
    ...run('git ls-files --others --exclude-standard'),
    ...(base ? run(`git diff --name-only --diff-filter=d ${base}...HEAD`) : []),
  ]);
  return [...files].map((file) => resolve(root, file)).filter((file) => existsSync(file));
};

const packagesWithTests = (root: string, suffix: '-js' | '-py'): Array<string> =>
  readdirSync(resolve(root, 'packages')).filter(
    (dir) => dir.endsWith(suffix) && existsSync(resolve(root, 'packages', dir, 'tests')),
  );

export const checkChanged = buildTask<CheckChangedParamsModel, CheckChangedModel>({
  description:
    'Lint, type-check and (with --withTests) test everything changed vs the working tree and --base. Dependency/config changes run everything.',

  name: CHECK_CHANGED,

  prompts: [
    { isOptional: true, key: 'base' },
    { isOptional: true, key: 'isFix' },
    { isOptional: true, key: 'withTests' },
  ],

  task: async ({ base, isFix = false, withTests = false }) => {
    const root = fromRoot();
    const changed = getChangedFiles(root, base);
    const jsFiles = changed.filter((f) => /\.(ts|tsx|js|jsx|mjs|cjs)$/.test(f));
    const pyFiles = changed.filter((f) => /\.py$/.test(f));
    const isFullJs = changed.some((f) => JS_GLOBAL.test(basename(f)) && !/-py\//.test(f));
    const isFullPy = changed.some((f) => PY_GLOBAL.test(basename(f)));

    if (!jsFiles.length && !pyFiles.length && !isFullJs && !isFullPy) {
      logger.info('checkChanged: no modified source, config or dependency files detected.');
      return {};
    }

    if (isFullPy || pyFiles.length) {
      logger.info(
        `checkChanged: Python (${isFullPy ? 'full run: config/dependency change' : 'changed files'})`,
      );
      await lintPython({ files: isFullPy ? undefined : pyFiles.join(','), isFix });
      await typeCheckPython({});
      if (withTests) {
        for (const pkg of packagesWithTests(root, '-py')) {
          await execute({ command: 'uv run pytest tests', root: resolve(root, 'packages', pkg) });
        }
      }
    }

    if (isFullJs || jsFiles.length) {
      logger.info(
        `checkChanged: JS/TS (${isFullJs ? 'full run: config/dependency change' : 'changed files'})`,
      );
      if (isFix) {
        await lint({ files: isFullJs ? undefined : jsFiles.join(','), isFix });
        await typeCheck({});
      } else {
        await Promise.all([
          lint({ files: isFullJs ? undefined : jsFiles.join(','), isFix }),
          typeCheck({}),
        ]);
      }
      if (withTests) {
        await test(isFullJs ? {} : { files: jsFiles.join(',') });
      }
    }

    return {};
  },
});
