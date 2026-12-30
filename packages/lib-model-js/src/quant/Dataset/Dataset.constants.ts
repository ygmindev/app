export const DATASET_RESOURCE_NAME = 'Dataset';

export const DATASET_RUN_JOB = 'datasetRunJob';

/** Workflow in the orchestrator config that refreshes every dataset. */
export const DATASET_JOB_NAME = 'market-data';

/** Workflow served by `service-job-py`: keep in sync with `service_job/worker`. */
export const DATASET_COLLECT_WORKFLOW = 'marketDataCollect';

export enum DATASET_RUN_STATUS {
  FAILURE = 'FAILURE',
  SUCCESS = 'SUCCESS',
}
