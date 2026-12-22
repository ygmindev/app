export type _RunCommandParamsModel = {
  args?: Array<string>;

  command: string;

  env?: Record<string, string | undefined>;

  input?: string;

  /** when true the child only sees `env`, nothing from the parent process */
  isEnvIsolated?: boolean;

  isSilent?: boolean;

  root?: string;

  timeout?: number;
};

export type _RunCommandModel = {
  isSuccess: boolean;

  isTimedOut: boolean;

  /** stdout and stderr, interleaved */
  output: string;

  stdout: string;
};
