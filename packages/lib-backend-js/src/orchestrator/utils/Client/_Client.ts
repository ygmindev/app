import {
  _SCHEDULER,
  _SCHEDULER_SYNC,
} from '@lib/backend/orchestrator/utils/buildScheduler/_buildScheduler.constants';
import {
  _WORKFLOW_RUN,
  _WORKFLOW_STOP,
} from '@lib/backend/orchestrator/utils/buildWorkflow/_buildWorkflow.constants';
import { type _WorkflowInputModel } from '@lib/backend/orchestrator/utils/buildWorkflow/_buildWorkflow.models';
import {
  type _ClientModel,
  type _ClientParamsModel,
} from '@lib/backend/orchestrator/utils/Client/_Client.models';
import {
  type ExecutionResultModel,
  type RunParamsModel,
  type ScheduleParamsModel,
  type StopParamsModel,
} from '@lib/backend/orchestrator/utils/Client/Client.models';
import { Bootstrappable } from '@lib/shared/core/utils/Bootstrappable/Bootstrappable';
import { ObjectId } from '@lib/shared/data/utils/ObjectId/ObjectId';
import { serde } from '@restatedev/restate-sdk';
import { connect, HttpCallError, type Ingress, rpc } from '@restatedev/restate-sdk-clients';

export class _Client extends Bootstrappable implements _ClientModel {
  protected _client!: Ingress;
  protected _id: string;

  constructor({ id }: _ClientParamsModel) {
    super();
    this._id = id ?? 'client';
  }

  async onInitialize(): Promise<void> {
    this._client = connect({ retry: true });
  }

  run = async ({
    context,
    id = new ObjectId().toString(),
    params,
    workflow,
  }: RunParamsModel): Promise<ExecutionResultModel> => {
    await this._client.send<_WorkflowInputModel>({
      handler: _WORKFLOW_RUN,
      key: id,
      opts: rpc.sendOpts({ input: serde.json }),
      parameter: { context, params },
      service: workflow,
    });
    return { id };
  };

  schedule = async ({ workflow }: ScheduleParamsModel): Promise<void> => {
    await this._client.send({
      handler: _SCHEDULER_SYNC,
      key: workflow,
      opts: rpc.sendOpts({ input: serde.empty }),
      parameter: undefined,
      service: _SCHEDULER,
    });
  };

  stop = async ({ id, workflow }: StopParamsModel): Promise<void> => {
    try {
      await this._client.send({
        handler: _WORKFLOW_STOP,
        key: id,
        opts: rpc.sendOpts({ input: serde.empty }),
        parameter: undefined,
        service: workflow,
      });
    } catch (e) {
      if (!(e instanceof HttpCallError && e.status === 404)) throw e;
    }
  };
}
