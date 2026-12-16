import { type Linter } from 'eslint';

export type LintConfigModel = {
  configFilename: string;

  exclude: Array<string>;

  include: Array<string>;

  unusedIgnore?: string;

  lintCommand(
    params: LintConfigModel,
    root: string,
    isFix?: boolean,
    files?: Array<string>,
  ): string;
};

export type _LintConfigModel = Linter.FlatConfig;
