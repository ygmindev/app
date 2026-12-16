#!/usr/bin/env node
const respond = (decision, userMessage = '', agentMessage = '') => {
  process.stdout.write(
    `${JSON.stringify({
      agent_message: agentMessage,
      hookSpecificOutput: {
        hookEventName: 'PreToolUse',
        permissionDecision: decision,
        permissionDecisionReason: agentMessage || userMessage,
      },
      permission: decision,
      user_message: userMessage,
    })}\n`,
  );
  process.exit(0);
};

const readStdin = async () => {
  let data = '';
  for await (const chunk of process.stdin) {
    data += chunk;
  }
  return data;
};

// command boundary: start of line or after whitespace / & | ; (
const RULES = [
  {
    agent:
      'Use uv (uv run / uv add / uv sync) or pnpm run run lintPython / testPython instead of poetry or pip.',
    decision: 'deny',
    pattern: /(^|[\s&|;(])(poetry|pip|pip3)\s/,
    user: 'Blocked legacy Python package manager command.',
  },
  {
    agent: 'Use pnpm and pnpm run run <task> --no-interactive instead of npm or yarn.',
    decision: 'deny',
    pattern: /(^|[\s&|;(])(npm|yarn)\s/,
    user: 'Blocked npm/yarn in pnpm monorepo.',
  },
  {
    agent: 'Never recursively delete the filesystem root, home directory, or the whole repository.',
    decision: 'deny',
    // rm -rf / ~ $HOME . .. * (and other flag spellings)
    pattern:
      /(^|[\s&|;(])rm\s+(-[a-zA-Z]+\s+|--[a-z-]+\s+)*(\/|\/\*|~|~\/|\$HOME|\.|\.\/|\.\.|\*)(\s|$)/,
    user: 'Blocked catastrophic rm command.',
  },
  {
    agent: 'A safety hook flagged this recursive/forced delete for user confirmation.',
    decision: 'ask',
    pattern: /(^|[\s&|;(])rm\s+(-[a-zA-Z]*[rR][a-zA-Z]*|--recursive)\b/,
    user: 'Recursive delete detected. Please review before running.',
  },
  {
    agent: 'A safety hook flagged this destructive git command for user confirmation.',
    decision: 'ask',
    pattern: /git\s+(reset\s+--hard|push\s+.*--force|push\s+.*-f\b|clean\s+-[a-zA-Z]*f)/,
    user: 'Destructive git command detected. Please review before running.',
  },
];

try {
  const input = JSON.parse((await readStdin()) || '{}');
  const command = input.command ?? input.tool_input?.command ?? '';
  const match = RULES.find(({ pattern }) => pattern.test(command));
  if (match) {
    respond(match.decision, match.user, match.agent);
  }
  respond('allow');
} catch (error) {
  respond(
    'deny',
    'Shell guard failed; blocking to be safe.',
    `guard-shell hook error: ${error instanceof Error ? error.message : String(error)}`,
  );
}
