import { type Document } from 'yaml';

export type JobScheduleModel = {
  app?: string;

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
