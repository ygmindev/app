import { _GCLOUD_DEPLOY_OPTIONS } from '@lib/backend/container/utils/ContainerHost/_ContainerHost.constants';
import {
  type _CloudRunServiceModel,
  type _ContainerHostModel,
  type _ContainerHostParamsModel,
} from '@lib/backend/container/utils/ContainerHost/_ContainerHost.models';
import {
  type ContainerHostDeployParamsModel,
  type HostedContainerModel,
} from '@lib/backend/container/utils/ContainerHost/ContainerHost.models';
import { EnvironmentVariableError } from '@lib/shared/environment/errors/EnvironmentVariableError/EnvironmentVariableError';
import { execFile } from 'child_process';
import { mkdtemp, rm, writeFile } from 'fs/promises';
import { tmpdir } from 'os';
import { join } from 'path';

export class _ContainerHost implements _ContainerHostModel {
  protected _options: Array<string>;
  protected _serviceAccount: string;

  constructor(params: _ContainerHostParamsModel = {}) {
    const project = params.project ?? process.env.SERVER_GCP_PROJECT;
    const region = params.region ?? process.env.SERVER_GCP_REGION;
    if (!project) throw new EnvironmentVariableError('SERVER_GCP_PROJECT');
    if (!region) throw new EnvironmentVariableError('SERVER_GCP_REGION');
    this._options = [`--project=${project}`, `--region=${region}`, '--quiet'];
    this._serviceAccount = `workers@${project}.iam.gserviceaccount.com`;
  }

  protected async _run(args: Array<string>): Promise<string> {
    return new Promise((resolve, reject) => {
      execFile('gcloud', ['run', ...args, ...this._options], (error, stdout) => {
        if (error) reject(error);
        else resolve(stdout.trim());
      });
    });
  }

  async deploy({
    concurrency,
    cpu,
    environment,
    image,
    memory,
    name,
  }: ContainerHostDeployParamsModel): Promise<string> {
    // variables are in a file, so that they are not in the command or in its errors
    const dir = await mkdtemp(join(tmpdir(), 'container-host-'));
    const file = join(dir, 'environment.yaml');
    try {
      // JSON is valid YAML
      await writeFile(file, JSON.stringify(environment), { mode: 0o600 });
      const url = await this._run([
        'deploy',
        name,
        `--concurrency=${concurrency}`,
        `--cpu=${cpu}`,
        `--env-vars-file=${file}`,
        `--image=${image}`,
        `--memory=${memory}Mi`,
        // an account without permissions: the default one can edit the project
        `--service-account=${this._serviceAccount}`,
        ..._GCLOUD_DEPLOY_OPTIONS,
      ]);
      if (!url) throw new Error(`${name} has no address`);
      return url;
    } finally {
      await rm(dir, { force: true, recursive: true });
    }
  }

  async list(): Promise<Array<HostedContainerModel>> {
    const services = JSON.parse(
      (await this._run(['services', 'list', '--format=json'])) || '[]',
    ) as Array<_CloudRunServiceModel>;
    return services.map(({ metadata, status }) => ({
      name: metadata.name,
      url: status?.url ?? '',
    }));
  }

  async remove(name: string): Promise<void> {
    if (!(await this.list()).some((v) => v.name === name)) return;
    await this._run(['services', 'delete', name]);
  }
}
