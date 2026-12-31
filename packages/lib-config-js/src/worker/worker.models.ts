import { type PLATFORM } from '@lib/shared/platform/platform.constants';

export type WorkerDeployModel = {
  /** number of cores */
  cpu: number;

  /** name of the image, without registry and tag */
  image: string;

  /** in MB */
  memory: number;

  /** each version is deployed as `<name>-<version>` */
  name: string;

  platform: PLATFORM;
};

export type WorkerConfigModel = {
  /** retries until a new worker has connected to the orchestrator, delay in milliseconds */
  registration: { delay: number; retries: number };

  /** how often and how long to check whether a container has started, in milliseconds */
  startup: { interval: number; timeout: number };

  /** in the order in which they are registered: Python first, as Node workflows call it */
  workers: Array<WorkerDeployModel>;
};
