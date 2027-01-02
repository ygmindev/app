import {
  type _WorkerModel,
  type _WorkerParamsModel,
} from '@lib/backend/orchestrator/utils/Worker/_Worker.models';
import { Bootstrappable } from '@lib/shared/core/utils/Bootstrappable/Bootstrappable';
import { uid } from '@lib/shared/core/utils/uid/uid';
import {
  connect,
  type Connection,
  createEndpointHandler,
  type EndpointOptions,
} from '@restatedev/restate-sdk';
import { createServer, type Server } from 'http';

export class _Worker extends Bootstrappable implements _WorkerModel {
  protected _closed: Promise<void>;
  protected _connection?: Connection;
  protected _id: string;
  protected _onClosed!: () => void;
  protected _server?: Server;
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

  protected async _connect(): Promise<void> {
    this._connection = connect({
      connection: { gracefulShutdown: false, workerId: this._id },
      services: this._services,
    });
    await this._connection.ready;
  }

  protected async _serve(identityKey: string): Promise<void> {
    const server = createServer(
      createEndpointHandler({
        bidirectional: false,
        identityKeys: [identityKey],
        services: this._services,
      }),
    );
    this._server = server;
    await new Promise<void>((resolve, reject) => {
      server.once('error', reject);
      server.listen(Number(process.env.PORT ?? 8080), resolve);
    });
  }

  async onCleanUp(): Promise<void> {
    const { _connection, _server } = this;
    this._connection = undefined;
    this._server = undefined;
    try {
      await _connection?.shutdown();
      // waits for the requests in progress
      _server && (await new Promise((resolve) => _server.close(resolve)));
    } finally {
      this._onClosed();
    }
  }

  async run(): Promise<void> {
    const identityKey = process.env.SERVER_RESTATE_IDENTITY_KEY;
    // without the key, requests cannot be verified: connect to the orchestrator instead (local development)
    await (identityKey ? this._serve(identityKey) : this._connect());
    await this._closed;
  }
}
