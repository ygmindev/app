export type JobScheduleModel = {
  app: string;
  cron: string;
  name: string;
};

export type JobConfigModel = {
  jobs: Array<JobScheduleModel>;

  timezone: string;

  workflowPathname: string;
};

export type _JobConfigModel = string;
