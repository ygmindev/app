export const DATASET_RESOURCE_NAME = 'Dataset';

export const DATASET_RUN_JOB = 'datasetRunJob';

/** Datasets that can be collected: keep in sync with `DATASET_SERVICES` in `lib-quant-py`. */
export enum DATASET_NAME {
  SOFR = 'sofr',
  SWAP = 'swap',
  TREASURY = 'treasury',
}

/** Orchestrator workflow that refreshes one dataset. */
export const DATASET_JOB_NAME: Record<DATASET_NAME, string> = {
  [DATASET_NAME.SOFR]: 'market-data-sofr',
  [DATASET_NAME.SWAP]: 'market-data-swap',
  [DATASET_NAME.TREASURY]: 'market-data-treasury',
};

/** Workflow served by `service-job-py`: keep in sync with `service_job/worker`. */
export const DATASET_COLLECT_WORKFLOW = 'marketDataCollect';

/** When each dataset workflow runs: weekdays, after New York's US market data is published. */
export const DATASET_SCHEDULE = { cron: '10 12 * * 1-5', timezone: 'America/New_York' };

export enum DATASET_RUN_STATUS {
  FAILURE = 'FAILURE',
  SUCCESS = 'SUCCESS',
}
