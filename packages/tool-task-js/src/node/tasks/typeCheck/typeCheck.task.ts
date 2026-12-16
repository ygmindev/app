import { fromRoot } from '@lib/backend/file/utils/fromRoot/fromRoot';
import { buildTask } from '@tool/task/core/utils/buildTask/buildTask';
import { execute } from '@tool/task/core/utils/execute/execute';
import { TYPE_CHECK } from '@tool/task/node/tasks/typeCheck/typeCheck.constants';
import {
  type TypeCheckModel,
  type TypeCheckParamsModel,
} from '@tool/task/node/tasks/typeCheck/typeCheck.models';
import { existsSync } from 'fs';
import { join } from 'path';

export const typeCheck = buildTask<TypeCheckParamsModel, TypeCheckModel>({
  description: 'Type-check the whole project (or --app / --project) with tsc --noEmit.',

  name: TYPE_CHECK,

  prompts: [
    { isOptional: true, key: 'app' },
    { isOptional: true, key: 'project' },
  ],

  task: async ({ project }, context) => {
    const appRoot = fromRoot();
    const root = context?.root ?? appRoot;
    const pkgTsconfig = join(root, 'tsconfig.json');
    const tsconfigPath =
      project ?? (existsSync(pkgTsconfig) ? pkgTsconfig : fromRoot('tsconfig.json'));
    await execute({
      command: `pnpm exec tsc --noEmit --project ${tsconfigPath}`,
      root: appRoot,
    });
    return {};
  },
});
