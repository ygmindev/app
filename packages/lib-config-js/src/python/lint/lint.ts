import { fromWorking } from '@lib/backend/file/utils/fromWorking/fromWorking';
import { type LintConfigModel } from '@lib/config/python/lint/lint.models';
import { testConfig } from '@lib/config/python/test/test';
import { Config } from '@lib/config/utils/Config/Config';

export const lintConfig = new Config<LintConfigModel>({
  params: () => ({
    command: ({ files, includeDirs, isFix = true }) => {
      const targets = (files?.length ? files : includeDirs).map((v) => `"${v}"`).join(' ');
      const checkCmd = `uv run ruff check --force-exclude ${isFix ? '--fix ' : ''}${targets}`;
      const formatCmd = `uv run ruff format --force-exclude ${isFix ? '' : '--check '}${targets}`;
      return `${checkCmd} && ${formatCmd}`;
    },

    includeDirs: [fromWorking('src'), testConfig.params().testDir],
  }),
});
