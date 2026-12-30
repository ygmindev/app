import { type TaskModel } from '@lib/backend/orchestrator/orchestrator.models';
import { statusUpdate } from '@lib/backend/orchestrator/tasks/statusUpdate/statusUpdate.task';
import { buildScheduler } from '@lib/backend/orchestrator/utils/buildScheduler/buildScheduler';
import { type ScheduleModel } from '@lib/backend/orchestrator/utils/buildScheduler/buildScheduler.models';
import { buildWorkflow } from '@lib/backend/orchestrator/utils/buildWorkflow/buildWorkflow';
import { STATUS_UPDATE } from '@lib/backend/orchestrator/utils/buildWorkflow/buildWorkflow.constants';
import { getClient } from '@lib/backend/orchestrator/utils/getClient/getClient';
import { withJobLogs } from '@lib/backend/orchestrator/utils/withJobLogs/withJobLogs';
import { _Worker } from '@lib/backend/orchestrator/utils/Worker/_Worker';
import {
  type WorkerModel,
  type WorkerParamsModel,
} from '@lib/backend/orchestrator/utils/Worker/Worker.models';
import { logger } from '@lib/shared/logging/utils/Logger/Logger';
import mapValues from 'lodash/mapValues';

export class Worker extends _Worker implements WorkerModel {
  protected _schedules: Array<ScheduleModel>;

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
    this._schedules = schedules;
  }

  protected async onReady(): Promise<void> {
    for (const { workflow } of this._schedules) {
      try {
        const client = await getClient();
        await client.schedule({ workflow });
      } catch (e) {
        logger.error(`could not schedule ${workflow}: ${(e as Error).message}`);
      }
    }
  }
}
