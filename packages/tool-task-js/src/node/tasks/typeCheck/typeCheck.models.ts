import { type AppTaskParamsModel } from '@tool/task/core/core.models';

export type TypeCheckParamsModel = Partial<AppTaskParamsModel> & {
  project?: string;

  updateBaseline?: boolean;
};

export type TypeCheckModel = Record<string, never>;

export type TypeCheckBaselineModel = Record<string, number>;
