import type * as childProcess from 'child_process';

import { ContainerHost } from '@lib/backend/container/utils/ContainerHost/ContainerHost';
import { withTest } from '@lib/shared/test/utils/withTest/withTest';
import { chmodSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'fs';
import { tmpdir } from 'os';
import { join } from 'path';

const { displayName } = withTest({ ContainerHost });

let mockDir: string;

// finds the ssh and docker scripts below first, so that the real shell command runs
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
    cpu: 1,
    environment: { A: 'b', SECRET: `p$a'ss "word"` },
    image: 'image:tag',
    memory: 2048,
    name: 'jobs',
  };

  const script = (name: string, body: string): void => {
    writeFileSync(join(mockDir, name), `#!/bin/sh\n${body}\n`);
    chmodSync(join(mockDir, name), 0o755);
  };

  const read = (name: string): string => readFileSync(join(mockDir, name), 'utf8');

  beforeEach(() => {
    mockDir = mkdtempSync(join(tmpdir(), 'container-host-'));
    script('ssh', `for command; do :; done\nexec sh -c "$command"`);
    script(
      'docker',
      [
        `echo "$*" >> '${mockDir}/calls'`,
        `case "$1" in`,
        `  run) cat /dev/stdin > '${mockDir}/env' ;;`,
        `  ps) printf 'jobs\\njobs-py\\n' ;;`,
        `esac`,
      ].join('\n'),
    );
  });

  afterEach(() => {
    rmSync(mockDir, { force: true, recursive: true });
  });

  test('deploys with its variables, which are not in the command', async () => {
    await new ContainerHost({ host: 'user@host' }).deploy(params);
    expect(read('env')).toBe(`A=b\nSECRET=p$a'ss "word"\n`);
    expect(read('calls')).toContain('--cpus=1 --memory=2048m --name=jobs image:tag');
    expect(read('calls')).not.toContain('word');
  });

  test('rejects a variable with multiple lines', async () => {
    await expect(
      new ContainerHost({ host: 'user@host' }).deploy({ ...params, environment: { A: 'b\nc' } }),
    ).rejects.toThrow();
  });

  test('rejects when the container cannot start', async () => {
    script('docker', 'echo "no such image" >&2; exit 1');
    await expect(new ContainerHost({ host: 'user@host' }).deploy(params)).rejects.toThrow(
      'no such image',
    );
  });

  test('lists the containers', async () => {
    expect(await new ContainerHost({ host: 'user@host' }).list()).toStrictEqual([
      'jobs',
      'jobs-py',
    ]);
  });

  test('removes only the exact name', async () => {
    const host = new ContainerHost({ host: 'user@host' });
    await host.remove('job');
    expect(read('calls')).not.toContain('rm job');
    await host.remove('jobs');
    expect(read('calls')).toContain('rm jobs\n');
  });
});
