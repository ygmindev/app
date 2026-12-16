import { fromRoot } from '@lib/backend/file/utils/fromRoot/fromRoot';
import { logger } from '@lib/shared/logging/utils/Logger/Logger';
import { buildTask } from '@tool/task/core/utils/buildTask/buildTask';
import { PROMPT_TYPE } from '@tool/task/core/utils/prompt/prompt.constants';
import { TYPE_CHECK } from '@tool/task/node/tasks/typeCheck/typeCheck.constants';
import {
  type TypeCheckBaselineModel,
  type TypeCheckModel,
  type TypeCheckParamsModel,
} from '@tool/task/node/tasks/typeCheck/typeCheck.models';
import { spawnSync } from 'child_process';
import { existsSync, readFileSync, writeFileSync } from 'fs';
import { join } from 'path';

const BASELINE_FILENAME = '.typecheck-baseline.json';

// `path/to/file.ts(12,3): error TS2345: message` (continuation lines are indented and ignored)
const DIAGNOSTIC = /^(?<file>[^\s(][^(]*)\(\d+,\d+\): error (?<code>TS\d+): (?<message>.*)$/;

// Keys are `file | code`: line numbers and message text are omitted because both are unstable
// (edits shift lines, and tsc prints union members in a run-dependent order).
const parse = (
  output: string,
): { counts: TypeCheckBaselineModel; messages: Record<string, Array<string>> } => {
  const counts: TypeCheckBaselineModel = {};
  const messages: Record<string, Array<string>> = {};
  for (const line of output.split('\n')) {
    const groups = DIAGNOSTIC.exec(line)?.groups;
    if (groups) {
      const key = `${groups.file.trim()} | ${groups.code}`;
      counts[key] = (counts[key] ?? 0) + 1;
      messages[key] = [...(messages[key] ?? []), line.trim()];
    }
  }
  return { counts, messages };
};

const readBaseline = (pathname: string): TypeCheckBaselineModel =>
  existsSync(pathname)
    ? (JSON.parse(readFileSync(pathname, 'utf8')) as TypeCheckBaselineModel)
    : {};

export const typeCheck = buildTask<TypeCheckParamsModel, TypeCheckModel>({
  description:
    'Type-check the whole project with tsc. Fails on any error not in .typecheck-baseline.json.',

  name: TYPE_CHECK,

  prompts: [
    { isOptional: true, key: 'app' },
    { isOptional: true, key: 'project' },
    { isOptional: true, key: 'updateBaseline', type: PROMPT_TYPE.CONFIRM },
  ],

  task: async ({ project, updateBaseline }, context) => {
    const appRoot = fromRoot();
    const root = context?.root ?? appRoot;
    const pkgTsconfig = join(root, 'tsconfig.json');
    const tsconfigPath =
      project ?? (existsSync(pkgTsconfig) ? pkgTsconfig : fromRoot('tsconfig.json'));
    const baselinePath = fromRoot(BASELINE_FILENAME);

    const res = spawnSync(
      'pnpm',
      ['exec', 'tsc', '--noEmit', '--pretty', 'false', '--project', tsconfigPath],
      { cwd: appRoot, encoding: 'utf8', maxBuffer: 100 * 1024 * 1024 },
    );
    const output = `${res.stdout ?? ''}\n${res.stderr ?? ''}`;
    const { counts: current, messages } = parse(output);
    const total = Object.values(current).reduce((sum, v) => sum + v, 0);

    if (res.status !== 0 && total === 0) {
      // tsc failed without reporting diagnostics (bad config, crash, ...)
      throw new Error(`tsc failed to run:\n${output.trim()}`);
    }

    if (updateBaseline) {
      // a scoped run (--app/--project) only sees part of the repo, so never shrink the baseline
      const merged =
        context?.app || project ? { ...readBaseline(baselinePath), ...current } : current;
      const sorted = Object.fromEntries(
        Object.entries(merged).sort(([a], [b]) => a.localeCompare(b)),
      );
      writeFileSync(baselinePath, `${JSON.stringify(sorted, null, 2)}\n`);
      logger.info(`typeCheck: baseline written (${total} known error(s)) -> ${BASELINE_FILENAME}`);
      return {};
    }

    const baseline = readBaseline(baselinePath);
    const added = Object.entries(current).flatMap(([key, count]) =>
      count > (baseline[key] ?? 0)
        ? [
            `${key}: ${count} (baseline ${baseline[key] ?? 0})`,
            ...messages[key].map((m) => `  ${m}`),
          ]
        : [],
    );

    if (added.length) {
      console.error(added.join('\n'));
      throw new Error(
        `TypeScript typeCheck failed: new errors not in ${BASELINE_FILENAME} (see above)`,
      );
    }

    logger.info(`typeCheck: no new errors (${total} known baseline error(s) remain)`);
    return {};
  },
});
