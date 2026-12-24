import { withTest } from '@lib/shared/test/utils/withTest/withTest';
import { removeEmptyDirs } from '@tool/task/core/tasks/garbageCollection/garbageCollection.task';
import { existsSync } from 'fs';
import { mkdir, mkdtemp, writeFile } from 'fs/promises';
import { tmpdir } from 'os';
import { join } from 'path';

const { displayName } = withTest({ removeEmptyDirs });

describe(displayName, () => {
  test('removes nested empty dirs but keeps the root and any dir with files', async () => {
    const root = await mkdtemp(join(tmpdir(), 'gc-empty-'));
    const jobs = join(root, 'src', 'service_job', 'jobs');
    const kept = join(root, 'src', 'service_job', 'data');
    await mkdir(jobs, { recursive: true });
    await mkdir(kept, { recursive: true });
    await writeFile(join(kept, 'main.py'), '');

    // skipped trees must not be walked/removed even if empty
    const skipped = join(root, 'node_modules', 'empty-pkg');
    await mkdir(skipped, { recursive: true });

    await removeEmptyDirs(root);

    expect(existsSync(root)).toBe(true);
    expect(existsSync(jobs)).toBe(false);
    expect(existsSync(join(root, 'src', 'service_job', 'jobs'))).toBe(false);
    expect(existsSync(join(kept, 'main.py'))).toBe(true);
    expect(existsSync(skipped)).toBe(true);
  });
});
