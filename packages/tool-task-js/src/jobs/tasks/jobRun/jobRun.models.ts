export type JobRunParamsModel = {
  /** comma-separated job names, takes precedence over `schedule` */
  jobs?: string;

  /** cron that fired */
  schedule?: string;
};

export type JobRunModel = Record<string, never>;
