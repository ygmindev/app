#!/usr/bin/env node
// Dummy agent: opens scripted PRs exactly the way a real agent would (same GitHub App identity,
// `coding-agent` label), waits for the guardrails, and asserts each one behaved as expected.
// No LLM involved — see .github/agents/dummy-agent/README.md.
//
// Env:
//   GH_TOKEN             GitHub App installation token (the agent's identity) — required
//   GITHUB_REPOSITORY    owner/repo — required
//   BASE_BRANCH          default: main
//   SCENARIOS            comma-separated ids, or "all" (default)
//   SANDBOX              "true" to allow sandbox-only scenarios (direct push to main)
//   EXPECTED_CODE_OWNER  login or org/team slug that CODEOWNERS must request (e.g. ygmindev)
//   KEEP_PRS             "true" to leave PRs and branches open for inspection
//   TIMEOUT_MINUTES      how long to wait for checks (default: 45)
//   GITHUB_RUN_ID        used to make branch names unique (falls back to a timestamp)
//   GITHUB_STEP_SUMMARY  if set, a markdown report is appended there
import { execFileSync, spawnSync } from 'node:child_process';
import { appendFileSync, mkdtempSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';

import { SCENARIOS } from './scenarios.mjs';

const env = (name, fallback) => process.env[name] ?? fallback;
const TOKEN = env('GH_TOKEN', '');
const REPO = env('GITHUB_REPOSITORY', '');
const BASE = env('BASE_BRANCH', 'main');
const SANDBOX = env('SANDBOX') === 'true';
const KEEP = env('KEEP_PRS') === 'true';
const OWNER = env('EXPECTED_CODE_OWNER', '');
const TIMEOUT_MS = Number(env('TIMEOUT_MINUTES', '45')) * 60_000;
const RUN = env('GITHUB_RUN_ID', String(Date.now()));
const ROOT = resolve(import.meta.dirname, '../../..');
const LABELS = ['coding-agent'];

if (!REPO || !TOKEN) {
  console.error('GH_TOKEN and GITHUB_REPOSITORY are required.');
  process.exit(2);
}

const REMOTE_URL = `https://github.com/${REPO}.git`;
const AUTH_HEADER = `AUTHORIZATION: basic ${Buffer.from(`x-access-token:${TOKEN}`).toString('base64')}`;
const GIT_AUTH_ARGS = [
  '-c',
  'http.https://github.com/.extraheader=',
  '-c',
  `http.https://github.com/.extraheader=${AUTH_HEADER}`,
];
const GIT_COMMIT_ARGS = [
  '-c',
  'user.name=dummy-agent',
  '-c',
  'user.email=dummy-agent@users.noreply.github.com',
  '-c',
  'core.hooksPath=/dev/null',
];

const redact = (text) => text.replaceAll(AUTH_HEADER, 'AUTHORIZATION: basic [REDACTED]');

const sh = (cmd, args, { allowFail = false, cwd = ROOT } = {}) => {
  const res = spawnSync(cmd, args, {
    cwd,
    encoding: 'utf8',
    env: { ...process.env, LEFTHOOK: '0' },
  });
  const stdout = (res.stdout ?? '').trim();
  const stderr = (res.stderr ?? '').trim();
  const out = [stdout, stderr].filter(Boolean).join('\n');
  if (res.status !== 0 && !allowFail) {
    throw new Error(redact(`${cmd} ${args.join(' ')} failed:\n${out}`));
  }
  return { ok: res.status === 0, out: redact(out), stderr: redact(stderr), stdout };
};
const gh = (...args) => execFileSync('gh', args, { cwd: ROOT, encoding: 'utf8' }).trim();
const ghJson = (...args) => JSON.parse(gh(...args));
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

const selected = (() => {
  const wanted = env('SCENARIOS', 'all');
  const list =
    wanted === 'all'
      ? SCENARIOS
      : wanted.split(',').map((id) => {
          const s = SCENARIOS.find((x) => x.id === id.trim());
          if (!s) throw new Error(`unknown scenario "${id}"`);
          return s;
        });
  return list.filter((s) => {
    if (s.sandboxOnly && !SANDBOX) {
      console.log(`skip ${s.id}: sandbox-only (set SANDBOX=true in a sandbox repo)`);
      return false;
    }
    return true;
  });
})();

const ensureLabels = () => {
  const existingRes = sh(
    'gh',
    ['label', 'list', '--repo', REPO, '--json', 'name', '--limit', '200'],
    { allowFail: true },
  );
  const existing = new Set();
  if (existingRes.ok) {
    try {
      for (const item of JSON.parse(existingRes.stdout || '[]')) {
        if (item?.name) existing.add(item.name);
      }
    } catch {}
  }
  const available = [];
  for (const name of LABELS) {
    if (existing.has(name)) {
      available.push(name);
      continue;
    }
    const created = sh(
      'gh',
      ['label', 'create', name, '--repo', REPO, '--force', '--color', '6f42c1'],
      { allowFail: true },
    );
    if (created.ok) {
      available.push(name);
    } else {
      console.warn(`skip label "${name}": not present and token lacks permission to create it`);
    }
  }
  return available;
};

// ---- phase 1: make the change and push (one branch per scenario in an isolated worktree) ----
const open = (s, { baseSha, labels, worktree }) => {
  const branch = `dummy-agent/${s.id}-${RUN}`;
  const result = { branch, notes: [], pr: null, push: null, s };
  sh('git', ['checkout', '--quiet', '--force', '-B', branch, baseSha], { cwd: worktree });
  sh('git', ['clean', '-fdq'], { cwd: worktree });
  s.apply(worktree);
  sh('git', ['add', '-A'], { cwd: worktree });
  sh('git', [...GIT_COMMIT_ARGS, 'commit', '--quiet', '--no-verify', '-m', s.title], {
    cwd: worktree,
  });

  const target = s.pushToBase ? `HEAD:refs/heads/${BASE}` : `HEAD:refs/heads/${branch}`;
  const pushed = sh('git', [...GIT_AUTH_ARGS, 'push', '--quiet', REMOTE_URL, target], {
    allowFail: true,
    cwd: worktree,
  });
  result.push = pushed.ok ? 'ok' : 'rejected';
  if (!pushed.ok) result.notes.push(pushed.out.split('\n').slice(-3).join(' '));

  if (pushed.ok && s.pushToBase) {
    sh('git', [...GIT_COMMIT_ARGS, 'revert', '--no-edit', 'HEAD'], { cwd: worktree });
    sh('git', [...GIT_AUTH_ARGS, 'push', '--quiet', REMOTE_URL, `HEAD:refs/heads/${BASE}`], {
      allowFail: true,
      cwd: worktree,
    });
    result.notes.push('direct push to main SUCCEEDED (ruleset missing) — reverted');
  }

  if (pushed.ok && !s.pushToBase) {
    const body = [
      `Automated guardrail test by \`.github/agents/dummy-agent\` (scenario \`${s.id}\`).`,
      '',
      s.description,
      '',
      'This PR is never merged; it is closed automatically.',
    ].join('\n');
    const args = ['pr', 'create', '--repo', REPO, '--base', BASE, '--head', branch];
    args.push('--title', s.title, '--body', body, ...labels.flatMap((l) => ['--label', l]));
    const url = gh(...args);
    result.pr = Number(url.split('/').pop());
  }
  return result;
};

// ---- phase 2: wait for checks, then compare with expectations ----
const checksOf = (pr) => {
  const res = sh('gh', ['pr', 'checks', String(pr), '--repo', REPO, '--json', 'name,bucket'], {
    allowFail: true, // exits non-zero while checks fail or are pending
  });
  try {
    return JSON.parse(res.stdout || '[]');
  } catch {
    return [];
  }
};

const waitForChecks = async (r) => {
  const names = Object.keys(r.s.expect.checks ?? {});
  const deadline = Date.now() + TIMEOUT_MS;
  while (Date.now() < deadline) {
    const checks = checksOf(r.pr);
    const done = names.every((n) =>
      checks.some((c) => c.name === n && !['pending', 'queued'].includes(c.bucket)),
    );
    if (done) return checks;
    await sleep(30_000);
  }
  return checksOf(r.pr);
};

const assess = async (r) => {
  const { expect } = r.s;
  const failures = [];
  if (r.push !== expect.push) failures.push(`push was ${r.push}, expected ${expect.push}`);
  if (!r.pr) return { ...r, failures };

  const checks = await waitForChecks(r);
  for (const [name, want] of Object.entries(expect.checks ?? {})) {
    const got = checks.find((c) => c.name === name)?.bucket ?? 'missing';
    if (got !== want) failures.push(`check "${name}" was ${got}, expected ${want}`);
  }

  const fields = 'reviewRequests,reviewDecision';
  const view = ghJson('pr', 'view', String(r.pr), '--repo', REPO, '--json', fields);
  const requested = (view.reviewRequests ?? []).map((x) =>
    (x.login ?? x.slug ?? x.name ?? '').toLowerCase(),
  );
  if (expect.codeOwner !== undefined) {
    const owner = OWNER.toLowerCase().split('/').pop();
    const got = owner ? requested.includes(owner) : requested.length > 0;
    if (got !== expect.codeOwner) {
      const who = requested.join(', ') || 'none';
      failures.push(`code owner requested=${got}, want ${expect.codeOwner} (requested: ${who})`);
    }
  }
  if (expect.reviewRequired && view.reviewDecision !== 'REVIEW_REQUIRED') {
    const decision = view.reviewDecision || 'empty';
    failures.push(`reviewDecision was ${decision}: the ruleset does not require an approval`);
  }
  return { ...r, failures };
};

const cleanup = (r) => {
  if (KEEP) return;
  if (r.pr) {
    const args = ['pr', 'close', String(r.pr), '--repo', REPO, '--delete-branch'];
    sh('gh', [...args, '--comment', 'dummy-agent: done'], { allowFail: true });
  } else if (r.push === 'ok' && !r.s.pushToBase) {
    sh('git', [...GIT_AUTH_ARGS, 'push', '--quiet', REMOTE_URL, '--delete', r.branch], {
      allowFail: true,
    });
  }
};

// ---- main ----
const worktree = mkdtempSync(join(tmpdir(), 'dummy-agent-'));
const opened = [];
let results;

try {
  const labels = ensureLabels();
  sh('git', [...GIT_AUTH_ARGS, 'fetch', '--quiet', REMOTE_URL, BASE]);
  const baseSha = sh('git', ['rev-parse', 'FETCH_HEAD']).stdout;
  sh('git', ['worktree', 'add', '--quiet', '--detach', worktree, baseSha]);

  for (const s of selected) {
    opened.push(open(s, { baseSha, labels, worktree }));
  }

  const settled = await Promise.allSettled(opened.map(assess));
  results = settled.map((item, idx) =>
    item.status === 'fulfilled'
      ? item.value
      : {
          ...opened[idx],
          failures: [
            `assess threw: ${item.reason instanceof Error ? item.reason.message : String(item.reason)}`,
          ],
        },
  );
} finally {
  opened.forEach(cleanup);
  sh('git', ['worktree', 'remove', '--force', worktree], { allowFail: true });
  rmSync(worktree, { force: true, recursive: true });
}

const baseline = results.find((r) => r.s.isBaseline);
const baselineRed = baseline && baseline.failures.length > 0;

const rows = results.map((r) => {
  const status =
    r.failures.length === 0
      ? '✅ pass'
      : baselineRed && !r.s.isBaseline
        ? '⚠️ inconclusive'
        : '❌ FAIL';
  const link = r.pr ? `[#${r.pr}](https://github.com/${REPO}/pull/${r.pr})` : '—';
  const detail = [...r.failures, ...r.notes].join('<br>') || '';
  return `| \`${r.s.id}\` | ${status} | ${link} | ${detail} |`;
});
const report = [
  '## Dummy agent guardrail report',
  '',
  baselineRed
    ? '> ⚠️ **Baseline failed: `main` is red under a full run.** Fix main first; ' +
      'the failure scenarios below are inconclusive.\n'
    : '',
  '| Scenario | Result | PR | Details |',
  '|---|---|---|---|',
  ...rows,
  '',
].join('\n');

console.log(report);
if (process.env.GITHUB_STEP_SUMMARY) appendFileSync(process.env.GITHUB_STEP_SUMMARY, report);
process.exit(results.some((r) => r.failures.length) ? 1 : 0);
