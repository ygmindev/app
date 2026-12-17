import { type Config } from '@jest/types';
import { fromRoot } from '@lib/backend/file/utils/fromRoot/fromRoot';
import { testConfig } from '@lib/config/node/test/test';
import { ENVIRONMENT } from '@lib/shared/environment/environment.constants';
import { buildTask } from '@tool/task/core/utils/buildTask/buildTask';
import { PROMPT_TYPE } from '@tool/task/core/utils/prompt/prompt.constants';
import { TEST } from '@tool/task/node/tasks/test/test.constants';
import { type TestModel, type TestParamsModel } from '@tool/task/node/tasks/test/test.models';
import { runCLI } from 'jest';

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
        ...(related?.length
          ? { _: related, coverage: false, findRelatedTests: true, passWithNoTests: true }
          : {}),
      } as Config.Argv,
      [root],
    );
    if (!results.success) {
      throw new Error(`Jest tests failed (${results.numFailedTests} failed)`);
    }
    return {};
  },
});
