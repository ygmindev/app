import {
  _RENDER_FAILED,
  _RENDER_LIVE,
  _RENDER_PAGE_SIZE,
  _RENDER_SHUTDOWN_SECONDS,
  _RENDER_URL,
} from '@lib/backend/container/utils/ContainerHost/_ContainerHost.constants';
import {
  type _ContainerHostModel,
  type _ContainerHostParamsModel,
  type _DeployModel,
  type _ServiceModel,
} from '@lib/backend/container/utils/ContainerHost/_ContainerHost.models';
import { type ContainerHostDeployParamsModel } from '@lib/backend/container/utils/ContainerHost/ContainerHost.models';
import { workerConfig } from '@lib/config/worker/worker';
import { runWithRetry } from '@lib/shared/core/utils/runWithRetry/runWithRetry';
import { waitFor } from '@lib/shared/core/utils/waitFor/waitFor';
import { EnvironmentVariableError } from '@lib/shared/environment/errors/EnvironmentVariableError/EnvironmentVariableError';
import { HTTP_METHOD } from '@lib/shared/http/http.constants';
import { HttpImplementation } from '@lib/shared/http/utils/HttpImplementation/HttpImplementation';

export class _ContainerHost implements _ContainerHostModel {
  protected _http: HttpImplementation;
  protected _ownerId: string;

  constructor(params: _ContainerHostParamsModel = {}) {
    const apiKey = params.apiKey ?? process.env.SERVER_RENDER_API_KEY;
    if (!apiKey) {
      throw new EnvironmentVariableError('SERVER_RENDER_API_KEY');
    }
    if (!process.env.SERVER_RENDER_OWNER_ID) {
      throw new EnvironmentVariableError('SERVER_RENDER_OWNER_ID');
    }
    this._http = new HttpImplementation({
      request: {
        headers: {
          Accept: 'application/json',
          Authorization: `Bearer ${apiKey}`,
          'Content-Type': 'application/json',
        },
        timeout: 60_000,
      },
    });
    this._ownerId = process.env.SERVER_RENDER_OWNER_ID;
  }

  protected static _getPlan(cpu: number, memory: number): string {
    return `${cpu}c-${memory < 1024 ? `${memory}mb` : `${memory / 1024}g`}`;
  }

  protected async _request<TResult = void>(
    method: HTTP_METHOD,
    path: string,
    body?: unknown,
  ): Promise<TResult> {
    return (await this._http.request<unknown, TResult>(method, {
      params: body,
      url: `${_RENDER_URL}${path}`,
    })) as TResult;
  }

  protected async _services(name?: string): Promise<Array<_ServiceModel>> {
    const services: Array<_ServiceModel> = [];
    let cursor: string | undefined;
    do {
      const query = new URLSearchParams({
        limit: `${_RENDER_PAGE_SIZE}`,
        ownerId: this._ownerId,
        type: 'background_worker',
        ...(cursor ? { cursor } : {}),
        ...(name ? { name } : {}),
      });
      const page = await this._request<Array<{ cursor: string; service: _ServiceModel }>>(
        HTTP_METHOD.GET,
        `/services?${query.toString()}`,
      );
      services.push(...page.map(({ service }) => service));
      cursor = page.length === _RENDER_PAGE_SIZE ? page.at(-1)?.cursor : undefined;
    } while (cursor);
    return services;
  }

  async deploy({
    cpu,
    environment,
    image,
    memory,
    name,
  }: ContainerHostDeployParamsModel): Promise<void> {
    const { deployId, service } = await this._request<{ deployId: string; service: _ServiceModel }>(
      HTTP_METHOD.POST,
      '/services',
      {
        autoDeploy: 'no',
        envVars: Object.entries(environment).map(([key, value]) => ({ key, value })),
        image: {
          imagePath: image,
          ownerId: this._ownerId,
          registryCredentialId: process.env.SERVER_RENDER_REGISTRY_CREDENTIAL_ID || undefined,
        },
        name,
        ownerId: this._ownerId,
        serviceDetails: {
          maxShutdownDelaySeconds: _RENDER_SHUTDOWN_SECONDS,
          numInstances: 1,
          plan: _ContainerHost._getPlan(cpu, memory),
          runtime: 'image',
        },
        type: 'background_worker',
      },
    );

    const { startup } = workerConfig.params();
    const isLive = await waitFor({
      ...startup,
      condition: async () => {
        const { status } = await runWithRetry(
          async () =>
            this._request<_DeployModel>(
              HTTP_METHOD.GET,
              `/services/${service.id}/deploys/${deployId}`,
            ),
          { delay: startup.interval },
        );
        if (_RENDER_FAILED.includes(status)) throw new Error(`${name} is ${status}`);
        return status === _RENDER_LIVE;
      },
    });
    if (!isLive) throw new Error(`${name} did not start in time`);
  }

  async list(): Promise<Array<string>> {
    return (await this._services()).map(({ name }) => name);
  }

  async remove(name: string): Promise<void> {
    const service = (await this._services(name)).find((v) => v.name === name);
    service && (await this._request(HTTP_METHOD.DELETE, `/services/${service.id}`));
  }
}
