export const DATASET_RESOURCE_NAME = 'Dataset';

export const DATASET_RUN_JOB = 'datasetRunJob';

/** Job name in `lib-config-js` jobs config, passed as the `jobs` input of the workflow. */
export const DATASET_JOB_NAME = 'market-data';

export const DATASET_JOB_WORKFLOW = 'jobs.yaml';

export const DATASET_JOB_REF = 'main';

export enum DATASET_RUN_STATUS {
  FAILURE = 'FAILURE',
  SUCCESS = 'SUCCESS',
}
