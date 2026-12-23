export type JobDispatchParamsModel = {
  /** comma-separated job names, takes precedence over `schedule` */
  jobs?: string;

  /** cron that fired */
  schedule?: string;
};

export type JobDispatchModel = Record<string, never>;
