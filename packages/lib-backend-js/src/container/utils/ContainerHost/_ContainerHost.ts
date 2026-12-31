import {
  _DOCKER_RUN_OPTIONS,
  _SSH_OPTIONS,
} from '@lib/backend/container/utils/ContainerHost/_ContainerHost.constants';
import {
  type _ContainerHostModel,
  type _ContainerHostParamsModel,
} from '@lib/backend/container/utils/ContainerHost/_ContainerHost.models';
import { type ContainerHostDeployParamsModel } from '@lib/backend/container/utils/ContainerHost/ContainerHost.models';
import { InvalidArgumentError } from '@lib/shared/core/errors/InvalidArgumentError/InvalidArgumentError';
import { EnvironmentVariableError } from '@lib/shared/environment/errors/EnvironmentVariableError/EnvironmentVariableError';
import { execFile } from 'child_process';

export class _ContainerHost implements _ContainerHostModel {
  protected _host: string;

  constructor(params: _ContainerHostParamsModel = {}) {
    const host = params.host ?? process.env.SERVER_OCI_HOST;
    if (!host) throw new EnvironmentVariableError('SERVER_OCI_HOST');
    this._host = host;
  }

  protected static _quote(value: string): string {
    return `'${value.replaceAll("'", `'\\''`)}'`;
  }

  protected async _run(command: string, input = ''): Promise<string> {
    return new Promise((resolve, reject) => {
      const child = execFile('ssh', [..._SSH_OPTIONS, this._host, command], (error, stdout) => {
        if (error) reject(error);
        else resolve(stdout);
      });
      // when ssh exits early, the callback above reports the reason
      child.stdin?.on('error', () => undefined);
      child.stdin?.end(input);
    });
  }

  async deploy({
    cpu,
    environment,
    image,
    memory,
    name,
  }: ContainerHostDeployParamsModel): Promise<void> {
    const variables = Object.entries(environment).map(([key, value]) => {
      // a Docker env file has one variable per line, without escaping
      if (/[\r\n]/.test(value)) throw new InvalidArgumentError(`${key} has multiple lines`);
      return `${key}=${value}\n`;
    });
    const args = [
      ..._DOCKER_RUN_OPTIONS,
      `--cpus=${cpu}`,
      `--memory=${memory}m`,
      `--name=${name}`,
      image,
    ].map((v) => _ContainerHost._quote(v));
    // variables are sent as input, so that they are not in the command or in its errors
    await this._run(`cat | docker run --env-file=/dev/stdin ${args.join(' ')}`, variables.join(''));
  }

  async list(): Promise<Array<string>> {
    const names = await this._run("docker ps --all --format '{{.Names}}'");
    return names.split('\n').filter(Boolean);
  }

  async remove(name: string): Promise<void> {
    if (!(await this.list()).includes(name)) return;
    const quoted = _ContainerHost._quote(name);
    await this._run(
      `docker stop ${quoted} && docker rm ${quoted} && docker image prune --all --force`,
    );
  }
}
