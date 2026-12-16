import { fromRoot } from '@lib/backend/file/utils/fromRoot/fromRoot';
import { lintConfig } from '@lib/config/node/lint/lint';
import { buildTask } from '@tool/task/core/utils/buildTask/buildTask';
import { execute } from '@tool/task/core/utils/execute/execute';
import { LINT } from '@tool/task/node/tasks/lint/lint.constants';
import { type LintModel, type LintParamsModel } from '@tool/task/node/tasks/lint/lint.models';

export const lint = buildTask<LintParamsModel, LintModel>({
  description:
    'ESLint (with Prettier) for JS/TS files; pass --files=a.ts,b.ts and --isFix=false to only check.',

  name: LINT,

  prompts: [
    { isOptional: true, key: 'files' },
    { isOptional: true, key: 'isFix' },
  ],

  task: async ({ files, isFix = true }, context) => {
    const config = lintConfig.params();
    const root = context?.root ?? fromRoot();
    const fileList = files
      ? files
          .split(',')
          .map((v) => v.trim())
          .filter(Boolean)
      : undefined;
    await execute({
      command: config.lintCommand(config, root, isFix, fileList),
    });
    return {};
  },
});
