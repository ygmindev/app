import { type Document } from 'yaml';

export type JobScheduleModel = {
  /** package to run `command` in, the repo root by default */
  app?: string;

  /** jobs due together with the same `app` and `command` share one process if it has `{jobs}` */
  command: string;

  cron: string;

  name: string;
};

export type JobsConfigModel = {
  jobs: Array<JobScheduleModel>;

  timezone: string;

  workflowPathname: string;
};

export type _JobsConfigModel = Document;
