import { type EnvironmentConfigModel } from '@lib/config/environment/environment.models';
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
  /**
   * variables that every worker reads from the environment of the deploy job,
   * each one is a GitHub secret with the same name (see deploy-workers.yaml)
   */
  environment: Array<keyof EnvironmentConfigModel>;

  /** retries until a new worker has connected to the orchestrator, delay in milliseconds */
  registration: { delay: number; retries: number };

  /** how often and how long to check whether a container has started, in milliseconds */
  startup: { interval: number; timeout: number };

  /** in the order in which they are registered: Python first, as Node workflows call it */
  workers: Array<WorkerDeployModel>;
};
