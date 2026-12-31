import { type TaskModel } from '@lib/backend/orchestrator/orchestrator.models';
import { statusUpdate } from '@lib/backend/orchestrator/tasks/statusUpdate/statusUpdate.task';
import { buildScheduler } from '@lib/backend/orchestrator/utils/buildScheduler/buildScheduler';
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
    const schedules = workflows.flatMap(({ name, schedule }) =>
      schedule ? [{ ...schedule, workflow: name }] : [],
    );
    super({
      ...params,
      scheduler: schedules.length ? buildScheduler(schedules) : undefined,
      tasks: mapValues({ ...tasks, [STATUS_UPDATE]: statusUpdate as TaskModel }, (v) =>
        withJobLogs(v),
      ),
      workflows: workflows.map((v) => buildWorkflow(v)),
    });
  }
}
