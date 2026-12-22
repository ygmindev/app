import { type Config } from '@jest/types';
import { fromPackages } from '@lib/backend/file/utils/fromPackages/fromPackages';
import { fromRoot } from '@lib/backend/file/utils/fromRoot/fromRoot';
import { type testConfig as testConfigBase } from '@lib/config/node/test/test.base';
import { filterNil } from '@lib/shared/core/utils/filterNil/filterNil';
import { packageInfo } from '@lib/shared/core/utils/packageInfo/packageInfo';
import { ENVIRONMENT } from '@lib/shared/environment/environment.constants';
import { buildTask } from '@tool/task/core/utils/buildTask/buildTask';
import { PROMPT_TYPE } from '@tool/task/core/utils/prompt/prompt.constants';
import { runCommand } from '@tool/task/core/utils/runCommand/runCommand';
import { TEST } from '@tool/task/node/tasks/test/test.constants';
import { type TestModel, type TestParamsModel } from '@tool/task/node/tasks/test/test.models';
import { existsSync, readdirSync } from 'fs';
import { runCLI } from 'jest';

// Each package has its own platform (web, node, ...), so a run from the repo root is split into
// one process per package
const testPackages = async ({ files, match }: TestParamsModel): Promise<void> => {
  const packages = readdirSync(fromPackages()).filter(
    (pkg) => pkg.endsWith('-js') && existsSync(fromPackages(pkg, 'tests')),
  );
  const failed: Array<string> = [];
  for (const pkg of packages) {
    const { name = pkg } = packageInfo(fromPackages(pkg));
    const { isSuccess } = await runCommand({
      args: filterNil([
        'run',
        'run',
        TEST,
        `--app=${name}`,
        files && `--files=${files}`,
        match && `--match=${match}`,
        '--no-interactive',
      ]),
      command: 'pnpm',
      root: fromRoot(),
    });
    !isSuccess && failed.push(name);
  }
  if (failed.length) {
    throw new Error(`Jest tests failed in: ${failed.join(', ')}`);
  }
};

export const test = buildTask<TestParamsModel, TestModel>({
  context: {
    environment: ENVIRONMENT.TEST,
  },

  description:
    'Run Jest unit tests for a package (--app), optionally only tests related to --files.',

  name: TEST,

  prompts: [
    { isOptional: true, key: 'match' },

    { isOptional: true, key: 'isWatch', type: PROMPT_TYPE.CONFIRM },

    { isOptional: true, key: 'files' },
  ],

  task: async ({ files, isWatch, match }, context) => {
    const root = context?.root ?? fromRoot();
    if (root === fromRoot()) {
      if (isWatch) {
        throw new Error('--isWatch needs a package, e.g. --app=@lib/frontend');
      }
      await testPackages({ files, match });
      return {};
    }
    const { testConfig } = (await import(
      `@lib/config/node/test/test.${process.env.ENV_PLATFORM ?? 'base'}`
    )) as { testConfig: typeof testConfigBase };
    const config = testConfig.config({ isWatch, match, root });
    const related = files
      ?.split(',')
      .map((v) => v.trim())
      .filter(Boolean);
    const { results } = await runCLI(
      {
        config: JSON.stringify(config),
        runInBand: true,
        watch: isWatch,
        ...(related?.length ? { _: related, coverage: false, findRelatedTests: true } : {}),
        passWithNoTests: Boolean(related?.length || match),
      } as unknown as Config.Argv,
      [root],
    );
    if (!results.success) {
      throw new Error(`Jest tests failed (${results.numFailedTests} failed)`);
    }
    return {};
  },
});
