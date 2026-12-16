import { fromRoot } from '@lib/backend/file/utils/fromRoot/fromRoot';
import { buildTask } from '@tool/task/core/utils/buildTask/buildTask';
import { execute } from '@tool/task/core/utils/execute/execute';
import { TYPE_CHECK } from '@tool/task/node/tasks/typeCheck/typeCheck.constants';
import {
  type TypeCheckModel,
  type TypeCheckParamsModel,
} from '@tool/task/node/tasks/typeCheck/typeCheck.models';
import { spawnSync } from 'child_process';
import { existsSync } from 'fs';
import { join, relative, resolve } from 'path';

export const typeCheck = buildTask<TypeCheckParamsModel, TypeCheckModel>({
  name: TYPE_CHECK,

  prompts: [
    { isOptional: true, key: 'app' },
    { isOptional: true, key: 'files' },
    { isOptional: true, key: 'project' },
  ],

  task: async ({ files, project }, context) => {
    const appRoot = fromRoot();
    const root = context?.root ?? appRoot;
    const pkgTsconfig = join(root, 'tsconfig.json');
    const tsconfigPath =
      project ?? (existsSync(pkgTsconfig) ? pkgTsconfig : fromRoot('tsconfig.json'));

    if (!files) {
      await execute({
        command: `pnpm exec tsc --noEmit --project "${tsconfigPath}"`,
        root: appRoot,
      });
      return {};
    }

    const targetRelFiles = new Set(
      files
        .split(',')
        .map((v) => v.trim())
        .filter(Boolean)
        .map((f) => relative(appRoot, resolve(root, f))),
    );

    const res = spawnSync(
      'pnpm',
      ['exec', 'tsc', '--noEmit', '--pretty', 'false', '--project', tsconfigPath],
      { cwd: appRoot, encoding: 'utf8', maxBuffer: 50 * 1024 * 1024 },
    );

    if (res.status === 0) {
      return {};
    }

    const output = `${res.stdout ?? ''}\n${res.stderr ?? ''}`;
    const matchingLines = output.split('\n').filter((line) => {
      const match = line.match(/^([^(]+)\(\d+,\d+\): error TS\d+:/);
      if (!match) return false;
      const diagRel = relative(appRoot, resolve(appRoot, match[1].trim()));
      return targetRelFiles.has(diagRel);
    });

    if (matchingLines.length > 0) {
      console.error(matchingLines.join('\n'));
      throw new Error(
        `TypeScript typeCheck failed (${matchingLines.length} error(s) in target files)`,
      );
    }

    return {};
  },
});
