#!/usr/bin/env bash
set -euo pipefail

input="$(cat)"
cmd="$(printf '%s' "$input" | jq -r '.command // .tool_input.command // empty')"

respond() {
  local decision="$1" user_message="${2:-}" agent_message="${3:-}"
  jq -nc \
    --arg decision "$decision" \
    --arg user "$user_message" \
    --arg agent "$agent_message" \
    '{
      permission: $decision,
      user_message: $user,
      agent_message: $agent,
      hookSpecificOutput: {
        hookEventName: "PreToolUse",
        permissionDecision: $decision,
        permissionDecisionReason: (if $agent != "" then $agent else $user end)
      }
    }'
  exit 0
}

if [[ -z "$cmd" ]]; then
  respond allow
fi

if [[ "$cmd" =~ (^|[[:space:]\&\|\;])(poetry|pip|pip3)[[:space:]] ]]; then
  respond deny \
    "Blocked legacy Python package manager command." \
    "Use uv (uv run / uv add / uv sync) or pnpm run run lintPython / testPython instead of poetry or pip."
fi

if [[ "$cmd" =~ (^|[[:space:]\&\|\;])(npm|yarn)[[:space:]] ]]; then
  respond deny \
    "Blocked npm/yarn in pnpm monorepo." \
    "Use pnpm and pnpm run run <task> --no-interactive instead of npm or yarn."
fi

if [[ "$cmd" =~ git[[:space:]]+(reset[[:space:]]+--hard|push[[:space:]]+.*--force|clean[[:space:]]+-f) ]]; then
  respond ask \
    "Destructive git command detected. Please review before running." \
    "A safety hook flagged this destructive git command for user confirmation."
fi

respond allow
