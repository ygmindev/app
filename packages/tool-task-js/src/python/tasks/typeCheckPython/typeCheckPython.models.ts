import { type AppTaskParamsModel } from '@tool/task/core/core.models';

export type TypeCheckPythonParamsModel = Partial<AppTaskParamsModel> & {
  files?: string;
};

export type TypeCheckPythonModel = Record<string, never>;
