import { fromRoot } from '@lib/backend/file/utils/fromRoot/fromRoot';
import {
  BUILD_DIR,
  CACHE_DIR,
  DIST_DIR,
  EXTENSIONS_BASE,
  TEMP_DIR,
} from '@lib/config/file/file.constants';
import { _lint } from '@lib/config/node/lint/_lint';
import { ESLINT_CONFIG_FILENAME } from '@lib/config/node/lint/lint.constants';
import { type _LintConfigModel, type LintConfigModel } from '@lib/config/node/lint/lint.models';
import { Config } from '@lib/config/utils/Config/Config';
import { cartesianString } from '@lib/shared/core/utils/cartesianString/cartesianString';

export const lintConfig = new Config<LintConfigModel, _LintConfigModel>({
  config: _lint,

  params: () => ({
    configFilename: ESLINT_CONFIG_FILENAME,

    exclude: [
      ...[
        BUILD_DIR,
        CACHE_DIR,
        DIST_DIR,
        TEMP_DIR,
        'node_modules',
        '.venv',
        'coverage',
        'ios/Pods',
        'android/.gradle',
      ].map((dir) => `**/${dir}/**`),
      '**/packages/tool-task-js/templates/**',
    ],

    include: cartesianString(['src/**/*', 'tests/**/*'], EXTENSIONS_BASE),

    indentWidth: 2,

    isParenthesis: true,

    isSameLine: true,

    isSingleQuote: true,

    isSpacing: true,

    isTrailingComma: true,

    lintCommand: (config, root, isFix = true, files) => {
      const { configFilename, exclude, include } = config;
      const appRoot = fromRoot();
      const targets = files?.length
        ? files.map((file) => `"${file}"`).join(' ')
        : root === appRoot
          ? include.map((v) => `"${appRoot}/packages/*/${v}"`).join(' ')
          : include.map((v) => `"${root}/${v}"`).join(' ');
      return `pnpm exec eslint --config "${fromRoot(configFilename)}" ${
        isFix ? '--fix' : ''
      } --no-error-on-unmatched-pattern ${exclude
        .map((pattern) => `--ignore-pattern "${pattern}"`)
        .join(' ')} ${targets}`;
    },

    printWidth: 100,

    unusedIgnore: '^_',
  }),
});
