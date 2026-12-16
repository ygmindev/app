#!/usr/bin/env node
import { spawnSync } from 'node:child_process';
import { existsSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '../..');
const MAX_LINES = 40;

const readStdin = async () => {
  let data = '';
  for await (const chunk of process.stdin) {
    data += chunk;
  }
  return data;
};

const run = (cmd, args) =>
  spawnSync(cmd, args, { cwd: root, encoding: 'utf8', maxBuffer: 20 * 1024 * 1024 });

const input = JSON.parse((await readStdin()) || '{}');
const file = input.file_path ?? input.tool_input?.file_path;

if (!file || !existsSync(file)) {
  process.exit(0);
}

let result;
let label;

if (/\.py$/.test(file)) {
  label = 'uv run ruff';
  result = run('uv', ['run', 'ruff', 'check', '--fix', '--force-exclude', file]);
  if (result.status === 0) {
    result = run('uv', ['run', 'ruff', 'format', '--force-exclude', file]);
  }
} else if (/\.(ts|tsx|js|jsx|mjs|cjs|json)$/.test(file)) {
  label = 'pnpm exec prettier';
  result = run('pnpm', ['exec', 'prettier', '--write', file]);
} else {
  process.exit(0);
}

if (result.status === 0) {
  process.exit(0);
}

const lines = `${result.stdout ?? ''}\n${result.stderr ?? ''}`
  .split('\n')
  .filter((line) => line.trim());
const shown = lines.slice(0, MAX_LINES).join('\n');
process.stderr.write(
  `Formatting/lint errors remain in ${file} (${label}):\n${shown}${
    lines.length > MAX_LINES ? `\n... ${lines.length - MAX_LINES} more line(s)` : ''
  }\n`,
);
process.exit(2);
