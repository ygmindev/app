export type ClientRunParamsModel = {
  /** JSON, e.g. `--params='{"test":"hello"}'` */
  params?: string;

  workflow: string;
};

export type ClientRunModel = string;
