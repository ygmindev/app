export type JobScheduleModel = {
  /** package that runs the job, e.g. `service_job` */
  app: string;

  /** POSIX cron, in the config's `timezone` */
  cron: string;

  /** name the job is registered under in `app` */
  name: string;
};

export type JobConfigModel = {
  jobs: Array<JobScheduleModel>;

  timezone: string;

  workflowPathname: string;
};
