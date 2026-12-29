import { type TaskModel } from '@lib/backend/orchestrator/orchestrator.models';
import { statusUpdate } from '@lib/backend/orchestrator/tasks/statusUpdate/statusUpdate.task';
import { buildWorkflow } from '@lib/backend/orchestrator/utils/buildWorkflow/buildWorkflow';
import { STATUS_UPDATE } from '@lib/backend/orchestrator/utils/buildWorkflow/buildWorkflow.constants';
import { withJobLogs } from '@lib/backend/orchestrator/utils/withJobLogs/withJobLogs';
import { _Worker } from '@lib/backend/orchestrator/utils/Worker/_Worker';
import {
  type WorkerModel,
  type WorkerParamsModel,
} from '@lib/backend/orchestrator/utils/Worker/Worker.models';
import mapValues from 'lodash/mapValues';

export class Worker extends _Worker implements WorkerModel {
  constructor({ tasks, workflows, ...params }: WorkerParamsModel) {
    super({
      ...params,
      tasks: mapValues({ ...tasks, [STATUS_UPDATE]: statusUpdate as TaskModel }, (v) =>
        withJobLogs(v),
      ),
      workflows: workflows.map((v) => buildWorkflow(v)),
    });
  }
}
