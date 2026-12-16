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
import { existsSync } from 'fs';
import { resolve } from 'path';

const getChangedFiles = (root: string, base?: string): Array<string> => {
  const files = new Set<string>();
  const porcelain = execSync('git status --porcelain -uall', { cwd: root, encoding: 'utf8' });
  for (const line of porcelain.split('\n')) {
    if (!line.trim()) continue;
    // skip deleted entries (staged or unstaged): nothing to check
    if (line.slice(0, 2).includes('D')) continue;
    const rawPath = line.slice(3).trim();
    const [, renamedPath] = rawPath.split(' -> ');
    const targetPath = renamedPath ?? rawPath;
    files.add(targetPath);
  }
  if (base) {
    const diffOut = execSync(`git diff --name-only --diff-filter=d ${base}...HEAD`, {
      cwd: root,
      encoding: 'utf8',
    });
    for (const line of diffOut.split('\n')) {
      if (line.trim()) files.add(line.trim());
    }
  }
  return Array.from(files)
    .map((file) => resolve(root, file))
    .filter((file) => existsSync(file));
};

const getPackageName = (pathname: string): string | undefined =>
  pathname.match(/\/packages\/([^/]+-js)\//)?.[1];

export const checkChanged = buildTask<CheckChangedParamsModel, CheckChangedModel>({
  description:
    'Lint, type-check and (with --withTests) test everything changed vs the working tree and --base.',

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

    if (!jsFiles.length && !pyFiles.length) {
      logger.info('checkChanged: no modified JS/TS or Python files detected.');
      return {};
    }

    if (pyFiles.length) {
      logger.info(`checkChanged: linting ${pyFiles.length} Python file(s) with uv + ruff`);
      await lintPython({ files: pyFiles.join(','), isFix });
      logger.info(`checkChanged: type-checking ${pyFiles.length} Python file(s) with uv + ty`);
      await typeCheckPython({ files: pyFiles.join(',') });
      if (withTests) {
        const pyPackages = Array.from(
          new Set(
            pyFiles
              .map((f) => f.match(/packages\/([^/]+-py)\//)?.[1])
              .filter((v): v is string => Boolean(v)),
          ),
        );
        for (const pkg of pyPackages) {
          const testsDir = resolve(root, 'packages', pkg, 'tests');
          if (existsSync(testsDir)) {
            logger.info(`checkChanged: running pytest for ${pkg}`);
            await execute({
              command: `uv run pytest "${testsDir}"`,
              root: resolve(root, 'packages', pkg),
            });
          }
        }
      }
    }

    if (jsFiles.length) {
      logger.info(`checkChanged: linting ${jsFiles.length} JS/TS file(s) with ESLint`);
      await lint({ files: jsFiles.join(','), isFix });

      // a change can break any dependent package, so always type-check the whole project
      logger.info('checkChanged: running TypeScript typeCheck');
      await typeCheck({});

      if (withTests) {
        const filesByPackage = new Map<string, Array<string>>();
        for (const file of jsFiles) {
          const pkg = getPackageName(file);
          pkg && filesByPackage.set(pkg, [...(filesByPackage.get(pkg) ?? []), file]);
        }
        for (const [pkg, files] of filesByPackage) {
          const pkgRoot = resolve(root, 'packages', pkg);
          if (existsSync(resolve(pkgRoot, 'tests'))) {
            logger.info(
              `checkChanged: running Jest tests related to ${files.length} file(s) in ${pkg}`,
            );
            await test({ files: files.join(',') }, { root: pkgRoot });
          }
        }
      }
    }

    return {};
  },
});
