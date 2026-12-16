export type LintCommandParamsModel = {
  files?: Array<string>;

  includeDirs: Array<string>;

  isFix?: boolean;
};

export type LintConfigModel = {
  includeDirs: Array<string>;

  command(params: LintCommandParamsModel): string;
};
