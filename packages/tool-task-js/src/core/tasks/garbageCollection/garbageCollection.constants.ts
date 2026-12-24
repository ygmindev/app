import { CLEAN_PATTERNS } from '@lib/config/file/file.constants';

export const GARBAGE_COLLECTION = 'garbageCollection';

export const GARBAGE_COLLECTION_PATTERNS = CLEAN_PATTERNS;

export const GARBAGE_COLLECTION_SKIP_DIRS = [
  '.git',
  '.venv',
  '.tox',
  'node_modules',
  'ios',
] as const;
