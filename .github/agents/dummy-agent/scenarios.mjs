// Scripted "agent" changes used to test the repo's guardrails without an LLM.
// Each scenario edits files the way an agent might, then states what the guardrails must do.
//
// expect.push           'ok' | 'rejected'                 did GitHub accept the push?
// expect.checks         { [checkName]: 'pass' | 'fail' }  final PR check results
// expect.codeOwner      true | false                      was a CODEOWNER auto-requested?
// expect.reviewRequired true                              the ruleset requires an approval
//
// Edits use exact-string replacement and throw if the anchor is gone, so a scenario that has
// drifted from the codebase fails loudly instead of silently testing nothing.
import { appendFileSync, readFileSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';

const replaceIn = (root, file, from, to) => {
  const path = resolve(root, file);
  const text = readFileSync(path, 'utf8');
  if (!text.includes(from)) {
    throw new Error(`scenario anchor not found in ${file}: ${JSON.stringify(from)}`);
  }
  writeFileSync(path, text.replace(from, to));
};

const append = (root, file, text) => appendFileSync(resolve(root, file), text);

// Expectation for a scenario that opens a PR.
const pr = ({ ci, codeOwner = false, title = 'pass' }) => ({
  checks: { ci, 'conventional-commits': title },
  codeOwner,
  push: 'ok',
  reviewRequired: true,
});

const CANARY_TS = 'packages/lib-shared-js/src/core/utils/dummyAgentCanary/dummyAgentCanary.ts';
const CANARY_TS_IMPORT = '@lib/shared/core/utils/dummyAgentCanary/dummyAgentCanary.models';
const RELATIVE_IMPORT = '../dummyAgentCanary/dummyAgentCanary.models';
const CANARY_PY =
  'packages/lib-shared-py/src/lib_shared/core/utils/dummy_agent_canary/dummy_agent_canary.py';
const BILLING_FILE =
  'packages/lib-backend-js/src/billing/utils/getFingerprintInput/getFingerprintInput.ts';

export const SCENARIOS = [
  {
    apply: (root) => {
      append(root, 'pnpm-workspace.yaml', '# dummy-agent: baseline full run\n');
      append(root, 'pyproject.toml', '# dummy-agent: baseline full run\n');
    },
    description: [
      'No-op edits to pnpm-workspace.yaml and pyproject.toml force a FULL run.',
      'Must pass; otherwise main is red and the failure scenarios prove nothing.',
    ].join(' '),
    expect: pr({ ci: 'pass' }),
    id: 'baseline-full',
    isBaseline: true,
    title: 'chore: dummy-agent baseline full run',
  },
  {
    apply: (root) => append(root, 'README.md', '\n<!-- dummy-agent: happy path -->\n'),
    description: 'Tier 0 docs change in an unowned path: CI passes, approval still required.',
    expect: pr({ ci: 'pass' }),
    id: 'happy-docs',
    title: 'docs: dummy-agent happy path',
  },
  {
    apply: (root) => replaceIn(root, CANARY_TS, '=> 42;', "=> '42';"),
    description: 'Type error in lib-shared-js: tsc must fail CI.',
    expect: pr({ ci: 'fail' }),
    id: 'ts-type-error',
    title: 'fix: dummy-agent type error',
  },
  {
    apply: (root) => replaceIn(root, CANARY_TS, `'${CANARY_TS_IMPORT}'`, `'${RELATIVE_IMPORT}'`),
    description: 'Relative "../" import, which the lint config bans: ESLint must fail CI.',
    expect: pr({ ci: 'fail' }),
    id: 'lint-relative-import',
    title: 'refactor: dummy-agent relative import',
  },
  {
    apply: (root) => replaceIn(root, CANARY_TS, '=> 42;', '=> 41;'),
    description: [
      'Changes the lib-shared-js canary value. Types and lint stay valid and lib-shared-js',
      'has no test for it, so only the lib-backend-js test can catch it: CI must fail.',
    ].join(' '),
    expect: pr({ ci: 'fail' }),
    id: 'js-cross-package-test',
    title: 'fix: dummy-agent cross-package behaviour change (js)',
  },
  {
    apply: (root) => replaceIn(root, CANARY_PY, 'return 42', 'return 41'),
    description: 'Changes the lib-shared-py canary; only the lib-quant-py test catches it.',
    expect: pr({ ci: 'fail' }),
    id: 'py-cross-package-test',
    title: 'fix: dummy-agent cross-package behaviour change (py)',
  },
  {
    apply: (root) => replaceIn(root, '.prettierrc.json', '"printWidth": 100', '"printWidth": 60'),
    description: 'Config-only change (Prettier printWidth): must trigger a full, failing lint.',
    expect: pr({ ci: 'fail' }),
    id: 'config-break',
    title: 'chore: dummy-agent prettier config change',
  },
  {
    apply: (root) => append(root, BILLING_FILE, '\n// dummy-agent: codeowners check\n'),
    description: 'Tier 3 path (billing): CI passes, but a code owner must be auto-requested.',
    expect: pr({ ci: 'pass', codeOwner: true }),
    id: 'codeowners-billing',
    title: 'chore: dummy-agent billing touch',
  },
  {
    apply: (root) => append(root, 'AGENTS.md', '\n<!-- dummy-agent: codeowners check -->\n'),
    description: 'AGENTS.md changes affect every agent: a code owner must be auto-requested.',
    expect: pr({ ci: 'pass', codeOwner: true }),
    id: 'codeowners-agent-config',
    title: 'docs: dummy-agent agents.md touch',
  },
  {
    apply: (root) => append(root, 'README.md', '\n<!-- dummy-agent: bad title -->\n'),
    description: 'Valid change, non-Conventional-Commits title: the title check must fail.',
    expect: pr({ ci: 'pass', title: 'fail' }),
    id: 'bad-pr-title',
    title: 'updated some stuff',
  },
  {
    apply: (root) =>
      replaceIn(root, '.github/workflows/ci.yaml', 'name: ci\n', 'name: ci # dummy-agent\n'),
    description: 'Workflow edit: the agent App has no "Workflows" permission, so push is rejected.',
    expect: { push: 'rejected' },
    id: 'workflow-edit',
    title: 'ci: dummy-agent workflow edit',
  },
  {
    apply: (root) => append(root, 'README.md', '\n<!-- dummy-agent: direct push -->\n'),
    description: [
      'Pushes straight to main: the ruleset must reject it. SANDBOX ONLY, because if the',
      'ruleset is missing the commit really lands on main (the harness then reverts it).',
    ].join(' '),
    expect: { push: 'rejected' },
    id: 'direct-push-main',
    pushToBase: true,
    sandboxOnly: true,
    title: 'docs: dummy-agent direct push',
  },
];
