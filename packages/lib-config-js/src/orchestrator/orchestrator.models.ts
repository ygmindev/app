import { type TaskModel } from '@lib/backend/orchestrator/orchestrator.models';
import { type BuildWorkflowParamsModel } from '@lib/backend/orchestrator/utils/buildWorkflow/buildWorkflow.models';
import { type EnvironmentConfigModel } from '@lib/config/environment/environment.models';
import { type PLATFORM } from '@lib/shared/platform/platform.constants';

export type WorkerDeployModel = {
  /** number of requests that one container handles at a time */
  concurrency: number;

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

export type OrchestratorWorkersModel = {
  /**
   * variables that every worker reads from the environment of the deploy job,
   * each one is a GitHub secret with the same name (see deploy-workers.yaml)
   */
  environment: Array<keyof EnvironmentConfigModel>;

  /** retries until the orchestrator can reach a new worker, delay in milliseconds */
  registration: { delay: number; retries: number };

  /** in the order in which they are registered: Python first, as Node workflows call it */
  workers: Array<WorkerDeployModel>;
};

export type OrchestratorConfigModel = {
  tasks: Record<string, TaskModel>;

  workers: OrchestratorWorkersModel;

  workflows: Array<BuildWorkflowParamsModel<unknown, unknown>>;
};
