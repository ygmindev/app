#!/usr/bin/env node
import { spawnSync } from 'node:child_process';
import { existsSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '../..');
const MAX_LINES = 40;
const NOISE = /(INFO|DEBUG): |injected env|^\$ |ELIFECYCLE|^Command failed with exit code|^\s*$/;

const readStdin = async () => {
  let data = '';
  for await (const chunk of process.stdin) {
    data += chunk;
  }
  return data;
};

const input = JSON.parse((await readStdin()) || '{}');
const file = input.file_path ?? input.tool_input?.file_path;

if (!file || !existsSync(file)) {
  process.exit(0);
}

const task = /\.py$/.test(file)
  ? ['lintPython']
  : /\.(ts|tsx|js|jsx|mjs|cjs)$/.test(file)
    ? ['lint', '--isFix=true']
    : undefined;

if (!task) {
  process.exit(0);
}

const result = spawnSync(
  'pnpm',
  ['run', 'run', task[0], `--files=${file}`, ...task.slice(1), '--no-interactive'],
  { cwd: root, encoding: 'utf8', maxBuffer: 20 * 1024 * 1024 },
);

if (result.status === 0) {
  process.exit(0);
}

const lines = [
  ...new Set(
    `${result.stdout ?? ''}\n${result.stderr ?? ''}`
      .split('\n')
      .filter((line) => !NOISE.test(line)),
  ),
];
const shown = lines.slice(0, MAX_LINES).join('\n');
process.stderr.write(
  `Lint errors remain in ${file} after auto-fix (pnpm run run ${task[0]}):\n${shown}${
    lines.length > MAX_LINES ? `\n... ${lines.length - MAX_LINES} more line(s)` : ''
  }\n`,
);
process.exit(2);
