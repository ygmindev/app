#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/../.."

input="$(cat)"
file_path="$(printf '%s' "$input" | jq -r '.file_path // .tool_input.file_path // empty')"

if [[ -z "$file_path" || ! -f "$file_path" ]]; then
  exit 0
fi

case "$file_path" in
  *.py)
    pnpm run run lintPython --files="$file_path" --no-interactive >/dev/null 2>&1 || true
    ;;
  *.ts | *.tsx | *.js | *.jsx | *.mjs | *.cjs)
    pnpm run run lint --files="$file_path" --isFix=true --no-interactive >/dev/null 2>&1 || true
    ;;
esac

exit 0
