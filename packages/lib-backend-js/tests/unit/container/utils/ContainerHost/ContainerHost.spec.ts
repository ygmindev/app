import type * as childProcess from 'child_process';

import { ContainerHost } from '@lib/backend/container/utils/ContainerHost/ContainerHost';
import { withTest } from '@lib/shared/test/utils/withTest/withTest';
import { chmodSync, existsSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'fs';
import { tmpdir } from 'os';
import { join } from 'path';

const { displayName } = withTest({ ContainerHost });

let mockDir: string;

// finds the gcloud script below first
jest.mock('child_process', () => {
  const actual = jest.requireActual<typeof childProcess>('child_process');
  return {
    ...actual,
    execFile: (
      file: string,
      args: Array<string>,
      callback: (error: Error | null, stdout: string) => void,
    ) =>
      actual.execFile(file, args, { env: { PATH: `${mockDir}:/usr/bin:/bin` } as never }, callback),
  };
});

describe(displayName, () => {
  const params = {
    concurrency: 1,
    cpu: 1,
    environment: { A: 'b\nc', SECRET: `p$a'ss "word"` },
    image: 'image:tag',
    memory: 2048,
    name: 'jobs',
  };
  const host = new ContainerHost({ project: 'project', region: 'region' });
  const url = 'https://jobs.run.app';

  const script = (body: string): void => {
    writeFileSync(join(mockDir, 'gcloud'), `#!/bin/sh\n${body}\n`);
    chmodSync(join(mockDir, 'gcloud'), 0o755);
  };

  const read = (name: string): string => readFileSync(join(mockDir, name), 'utf8');

  beforeEach(() => {
    mockDir = mkdtempSync(join(tmpdir(), 'container-host-test-'));
    script(
      [
        `echo "$*" >> '${mockDir}/calls'`,
        `for v; do case "$v" in --env-vars-file=*) cp "\${v#*=}" '${mockDir}/env';; esac; done`,
        `case "$2 $3" in`,
        `  deploy*) echo '${url}' ;;`,
        `  'services list') echo '[{"metadata":{"name":"jobs"},"status":{"url":"${url}"}}]' ;;`,
        `esac`,
      ].join('\n'),
    );
  });

  afterEach(() => {
    rmSync(mockDir, { force: true, recursive: true });
  });

  test('deploys with its variables, which are not in the command or kept in a file', async () => {
    await expect(host.deploy(params)).resolves.toBe(url);
    expect(JSON.parse(read('env'))).toStrictEqual(params.environment);
    const calls = read('calls');
    expect(calls).toContain('run deploy jobs --concurrency=1 --cpu=1');
    expect(calls).toContain('--image=image:tag --memory=2048Mi');
    expect(calls).toContain('--project=project --region=region --quiet');
    expect(calls).toContain('--service-account=workers@project.iam.gserviceaccount.com');
    expect(calls).not.toContain('word');
    const [, file] = /--env-vars-file=(\S+)/.exec(calls) ?? [];
    expect(existsSync(file)).toBe(false);
  });

  test('rejects when the container cannot start', async () => {
    script('echo "no such image" >&2; exit 1');
    await expect(host.deploy(params)).rejects.toThrow('no such image');
  });

  test('lists the containers', async () => {
    await expect(host.list()).resolves.toStrictEqual([{ name: 'jobs', url }]);
  });

  test('removes only the exact name', async () => {
    await host.remove('job');
    expect(read('calls')).not.toContain('delete');
    await host.remove('jobs');
    expect(read('calls')).toContain('run services delete jobs ');
  });
});
