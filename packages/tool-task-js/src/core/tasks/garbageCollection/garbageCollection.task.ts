import { clean } from '@lib/backend/file/utils/clean/clean';
import { fromRoot } from '@lib/backend/file/utils/fromRoot/fromRoot';
import { getAppRoot } from '@lib/backend/file/utils/getAppRoot/getAppRoot';
import { isArray } from '@lib/shared/core/utils/isArray/isArray';
import { logger } from '@lib/shared/logging/utils/Logger/Logger';
import {
  GARBAGE_COLLECTION,
  GARBAGE_COLLECTION_PATTERNS,
  GARBAGE_COLLECTION_SKIP_DIRS,
} from '@tool/task/core/tasks/garbageCollection/garbageCollection.constants';
import {
  type GarbageCollectionModel,
  type GarbageCollectionParamsModel,
} from '@tool/task/core/tasks/garbageCollection/garbageCollection.models';
import { appPrompt } from '@tool/task/core/utils/appPrompt/appPrompt';
import { buildTask } from '@tool/task/core/utils/buildTask/buildTask';
import { readdir, rmdir } from 'fs/promises';
import { join } from 'path';

const SKIP_DIRS = new Set<string>(GARBAGE_COLLECTION_SKIP_DIRS);

export const removeEmptyDirs = async (root: string): Promise<void> => {
  const walk = async (dir: string, isRoot: boolean): Promise<void> => {
    let entries;
    try {
      entries = await readdir(dir, { withFileTypes: true });
    } catch {
      return;
    }
    for (const entry of entries) {
      if (!entry.isDirectory() || entry.isSymbolicLink() || SKIP_DIRS.has(entry.name)) continue;
      await walk(join(dir, entry.name), false);
    }
    if (isRoot) return;
    try {
      if ((await readdir(dir)).length === 0) await rmdir(dir);
    } catch {}
  };

  await walk(root, true);
};

export const garbageCollection = buildTask<GarbageCollectionParamsModel, GarbageCollectionModel>({
  description: 'Clean temporary cache / folders',

  name: GARBAGE_COLLECTION,

  prompts: [{ ...appPrompt({ isMultiple: true, key: 'apps' }), isOptional: true }],

  task: async ({ apps }) => {
    const appsF = (isArray(apps) ? apps : (apps?.split(',') ?? []))
      .map((v) => v.trim())
      .filter(Boolean);

    const roots = appsF.length
      ? await Promise.all(appsF.map(async (app) => getAppRoot(app)))
      : [fromRoot()];

    for (const root of roots) {
      logger.info(`garbageCollection: ${root}`);
      await clean({ patterns: GARBAGE_COLLECTION_PATTERNS, root });
      await removeEmptyDirs(root);
    }

    return { roots };
  },
});
