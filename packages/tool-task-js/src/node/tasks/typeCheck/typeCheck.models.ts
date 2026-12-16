import { type AppTaskParamsModel } from '@tool/task/core/core.models';

export type TypeCheckParamsModel = Partial<AppTaskParamsModel> & {
  project?: string;
};

export type TypeCheckModel = Record<string, never>;
