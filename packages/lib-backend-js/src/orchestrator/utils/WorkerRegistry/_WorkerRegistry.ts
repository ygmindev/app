import { _CONNECT_PROTOCOL } from '@lib/backend/orchestrator/utils/WorkerRegistry/_WorkerRegistry.constants';
import {
  type _DeploymentModel,
  type _WorkerRegistryModel,
  type _WorkerRegistryParamsModel,
} from '@lib/backend/orchestrator/utils/WorkerRegistry/_WorkerRegistry.models';
import { type RegisteredWorkerModel } from '@lib/backend/orchestrator/utils/WorkerRegistry/WorkerRegistry.models';
import { workerConfig } from '@lib/config/worker/worker';
import { InvalidArgumentError } from '@lib/shared/core/errors/InvalidArgumentError/InvalidArgumentError';
import { runWithRetry } from '@lib/shared/core/utils/runWithRetry/runWithRetry';
import { EnvironmentVariableError } from '@lib/shared/environment/errors/EnvironmentVariableError/EnvironmentVariableError';
import { HTTP_METHOD } from '@lib/shared/http/http.constants';
import { HttpImplementation } from '@lib/shared/http/utils/HttpImplementation/HttpImplementation';

export class _WorkerRegistry implements _WorkerRegistryModel {
  protected _http: HttpImplementation;
  protected _url: string;

  constructor(params: _WorkerRegistryParamsModel = {}) {
    const token = params.token ?? process.env.SERVER_RESTATE_AUTH_TOKEN;
    const url = params.url ?? process.env.SERVER_RESTATE_ADMIN_URL;
    if (!token) {
      throw new EnvironmentVariableError('SERVER_RESTATE_AUTH_TOKEN');
    }
    if (!url) {
      throw new EnvironmentVariableError('SERVER_RESTATE_ADMIN_URL');
    }
    this._http = new HttpImplementation({
      request: {
        headers: {
          Accept: 'application/json',
          Authorization: `Bearer ${token}`,
          'Content-Type': 'application/json',
        },
        timeout: 60_000,
      },
    });
    this._url = url.replace(/\/+$/, '');
  }

  protected async _request<TResult = void>(
    method: HTTP_METHOD,
    path: string,
    body?: unknown,
  ): Promise<TResult> {
    return (await this._http.request<unknown, TResult>(method, {
      params: body,
      url: `${this._url}${path}`,
    })) as TResult;
  }

  async isDrained(id: string): Promise<boolean> {
    if (!/^\w+$/.test(id)) throw new InvalidArgumentError(`deployment ${id}`);
    const { rows } = await this._request<{ rows: Array<unknown> }>(HTTP_METHOD.POST, '/query', {
      query: `SELECT id FROM sys_invocation WHERE pinned_deployment_id = '${id}' AND status <> 'completed' LIMIT 1`,
    });
    return rows.length === 0;
  }

  async list(): Promise<Array<RegisteredWorkerModel>> {
    const { deployments } = await this._request<{ deployments: Array<_DeploymentModel> }>(
      HTTP_METHOD.GET,
      '/deployments',
    );
    return deployments.flatMap(({ created_at, id, uri }) =>
      uri?.startsWith(_CONNECT_PROTOCOL)
        ? [
            {
              created: new Date(created_at),
              id,
              name: uri.slice(_CONNECT_PROTOCOL.length).replace(/\/+$/, ''),
            },
          ]
        : [],
    );
  }

  async register(name: string): Promise<void> {
    await runWithRetry(
      async () =>
        this._request(HTTP_METHOD.POST, '/deployments', {
          force: false,
          uri: `${_CONNECT_PROTOCOL}${name}`,
        }),
      workerConfig.params().registration,
    );
  }

  async remove(id: string): Promise<void> {
    await this._request(HTTP_METHOD.DELETE, `/deployments/${encodeURIComponent(id)}?force=true`);
  }
}
