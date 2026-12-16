import { type AppTaskParamsModel } from '@tool/task/core/core.models';

export type LintPythonParamsModel = Partial<AppTaskParamsModel> & {
  files?: string;

  isFix?: boolean;
};

export type LintPythonModel = Record<string, never>;
