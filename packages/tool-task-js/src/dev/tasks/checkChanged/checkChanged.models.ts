export type CheckChangedParamsModel = {
  base?: string;

  isFix?: boolean;

  withTests?: boolean;
};

export type CheckChangedModel = Record<string, never>;
