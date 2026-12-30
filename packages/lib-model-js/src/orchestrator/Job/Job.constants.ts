export const JOB_RESOURCE_NAME = 'Job';

export enum JOB_TYPE {
  PIPELINE = 'pipeline',
  TASK = 'task',
  WORKFLOW = 'workflow',
}

export enum JOB_STATUS {
  CANCELLED = 'cancelled',
  FAIL = 'fail',
  RUNNING = 'running',
  STARTED = 'started',
  SUCCESS = 'success',
  UNKNOWN = 'unknown',
}

export const JOB_STATUS_FINISHED: ReadonlyArray<JOB_STATUS> = [
  JOB_STATUS.CANCELLED,
  JOB_STATUS.FAIL,
  JOB_STATUS.SUCCESS,
];
