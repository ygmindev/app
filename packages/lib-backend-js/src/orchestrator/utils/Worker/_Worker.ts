import {
  type _WorkerModel,
  type _WorkerParamsModel,
} from '@lib/backend/orchestrator/utils/Worker/_Worker.models';
import { Bootstrappable } from '@lib/shared/core/utils/Bootstrappable/Bootstrappable';
import { uid } from '@lib/shared/core/utils/uid/uid';
import { connect, type Connection, type EndpointOptions } from '@restatedev/restate-sdk';

export class _Worker extends Bootstrappable implements _WorkerModel {
  protected _closed: Promise<void>;
  protected _connection?: Connection;
  protected _id: string;
  protected _onClosed!: () => void;
  protected _services: EndpointOptions['services'];

  constructor({ id, scheduler, tasks, workflows }: _WorkerParamsModel) {
    super();
    this._id = `worker-${id ?? uid()}`;
    this._services = [
      ...workflows.map((workflow) => workflow(tasks)),
      ...(scheduler ? [scheduler] : []),
    ];
    this._closed = new Promise((resolve) => {
      this._onClosed = resolve;
    });
  }

  async onCleanUp(): Promise<void> {
    const { _connection } = this;
    this._connection = undefined;
    try {
      await _connection?.shutdown();
    } finally {
      this._onClosed();
    }
  }

  /** called once the engine can reach this worker */
  protected async onReady(): Promise<void> {}

  async run(): Promise<void> {
    this._connection = connect({
      connection: { gracefulShutdown: false, workerId: this._id },
      services: this._services,
    });
    await this._connection.ready;
    await this.onReady();
    await this._closed;
  }
}
