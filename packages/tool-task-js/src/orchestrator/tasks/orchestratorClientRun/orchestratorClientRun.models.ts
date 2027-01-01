export type OrchestratorClientRunParamsModel = {
  /** JSON, e.g. `--params='{"test":"hello"}'` */
  params?: string;

  workflow: string;
};

export type OrchestratorClientRunModel = string;
