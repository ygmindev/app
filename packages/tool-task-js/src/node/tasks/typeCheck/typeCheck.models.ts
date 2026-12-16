import { type AppTaskParamsModel } from '@tool/task/core/core.models';

export type TypeCheckParamsModel = Partial<AppTaskParamsModel> & {
  files?: string;

  project?: string;
};

export type TypeCheckModel = Record<string, never>;
