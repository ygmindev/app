import { type _BuildSchedulerModel } from '@lib/backend/orchestrator/utils/buildScheduler/_buildScheduler.models';
import { type _BuildWorkflowModel } from '@lib/backend/orchestrator/utils/buildWorkflow/_buildWorkflow.models';
import {
  type WorkerModel,
  type WorkerParamsModel,
} from '@lib/backend/orchestrator/utils/Worker/Worker.models';

export type _WorkerParamsModel = Omit<WorkerParamsModel, 'workflows'> & {
  scheduler?: _BuildSchedulerModel;
  workflows: Array<_BuildWorkflowModel<unknown, unknown>>;
};

export type _WorkerModel = WorkerModel;
