import { InvalidArgumentError } from '@lib/shared/core/errors/InvalidArgumentError/InvalidArgumentError';
import { logger } from '@lib/shared/logging/utils/Logger/Logger';
import { buildTask } from '@tool/task/core/utils/buildTask/buildTask';
import { execute } from '@tool/task/core/utils/execute/execute';
import {
  RUN_AGENT_HARNESS,
  RUN_AGENT_HARNESS_MODE,
  RUN_AGENT_HARNESS_MODES,
} from '@tool/task/dev/tasks/runAgentHarness/runAgentHarness.constants';
import {
  type RunAgentHarnessModeModel,
  type RunAgentHarnessModel,
  type RunAgentHarnessParamsModel,
  type RunAgentHarnessPassModel,
} from '@tool/task/dev/tasks/runAgentHarness/runAgentHarness.models';
import { createSign } from 'node:crypto';
import { existsSync, readFileSync } from 'node:fs';

const HARNESS = 'node .github/agents/dummy-agent/run.mjs';

const processEnv = process.env as Record<string, string | undefined>;

const text = (
  value: string | number | undefined,
  ...envNames: Array<string>
): string | undefined => {
  if (value !== undefined && String(value) !== '') return String(value);
  for (const envName of envNames) {
    if (processEnv[envName]) return processEnv[envName];
  }
  return undefined;
};

const isMode = (value: string): value is RunAgentHarnessModeModel =>
  (RUN_AGENT_HARNESS_MODES as ReadonlyArray<string>).includes(value);

const passesFor = (
  mode: RunAgentHarnessModeModel,
  keepPrs: boolean,
): Array<RunAgentHarnessPassModel> => {
  switch (mode) {
    case RUN_AGENT_HARNESS_MODE.ALL:
      return [
        { keepPrs: true, sandbox: false, scenarios: 'baseline-full' },
        { keepPrs: false, sandbox: false, scenarios: 'all' },
        { keepPrs: false, sandbox: true, scenarios: 'direct-push-main' },
      ];
    case RUN_AGENT_HARNESS_MODE.SANDBOX:
      return [{ keepPrs, sandbox: true, scenarios: 'direct-push-main' }];
    case RUN_AGENT_HARNESS_MODE.SMOKE:
      return [{ keepPrs: true, sandbox: false, scenarios: 'baseline-full' }];
    case RUN_AGENT_HARNESS_MODE.SUITE:
      return [{ keepPrs, sandbox: false, scenarios: 'all' }];
  }
};

const mintToken = async (
  appId: string,
  installationId: string,
  pemPath: string,
): Promise<string> => {
  if (!existsSync(pemPath)) {
    throw new InvalidArgumentError(`GITHUB_APP_PEM is not a file: ${pemPath}`);
  }
  const now = Math.floor(Date.now() / 1000);
  const header = Buffer.from(JSON.stringify({ alg: 'RS256', typ: 'JWT' })).toString('base64url');
  const payload = Buffer.from(
    JSON.stringify({ exp: now + 540, iat: now - 60, iss: appId }),
  ).toString('base64url');
  const sign = createSign('RSA-SHA256');
  sign.update(`${header}.${payload}`);
  sign.end();
  const jwt = `${header}.${payload}.${sign.sign(readFileSync(pemPath)).toString('base64url')}`;

  const response = await fetch(
    `https://api.github.com/app/installations/${installationId}/access_tokens`,
    {
      headers: {
        Accept: 'application/vnd.github+json',
        Authorization: `Bearer ${jwt}`,
      },
      method: 'POST',
    },
  );
  const body = (await response.json()) as { message?: string; token?: string };
  if (!response.ok || !body.token) {
    throw new Error(
      `GitHub installation token request failed (${response.status}): ${body.message ?? 'no token'}`,
    );
  }
  logger.info(`minted installation token (${body.token.length} chars)`);
  return body.token;
};

export const runAgentHarness = buildTask<RunAgentHarnessParamsModel, RunAgentHarnessModel>({
  description:
    'Open scripted dummy-agent PRs and assert CI, CODEOWNERS, and rulesets. ' +
    'Uses GITHUB_REPO, GITHUB_USERNAME, and GITHUB_TOKEN (or APP_ID, INSTALLATION_ID, GITHUB_APP_PEM).',

  name: RUN_AGENT_HARNESS,

  prompts: [
    { defaultValue: ['main'], isOptional: true, key: 'baseBranch' },
    { isOptional: true, key: 'keepPrs' },
    {
      defaultValue: [RUN_AGENT_HARNESS_MODE.SMOKE],
      isOptional: true,
      key: 'mode',
      options: RUN_AGENT_HARNESS_MODES.map((id) => ({ id })),
    },
    { isOptional: true, key: 'timeoutMinutes' },
  ],

  task: async (
    { baseBranch = 'main', keepPrs = false, mode = RUN_AGENT_HARNESS_MODE.SMOKE, timeoutMinutes },
    context,
  ) => {
    const modeF = text(mode, 'MODE') ?? RUN_AGENT_HARNESS_MODE.SMOKE;
    if (!isMode(modeF)) {
      throw new InvalidArgumentError(
        `mode must be ${RUN_AGENT_HARNESS_MODES.join(', ')} (got: ${modeF})`,
      );
    }
    const repository = text(undefined, 'GITHUB_REPO', 'GITHUB_REPOSITORY');
    if (!repository) {
      throw new InvalidArgumentError('GITHUB_REPO (or GITHUB_REPOSITORY) is required (owner/repo)');
    }

    let token = text(undefined, 'GITHUB_TOKEN', 'GH_TOKEN');
    if (!token) {
      const id = text(undefined, 'APP_ID');
      const installation = text(undefined, 'INSTALLATION_ID');
      const pem = text(undefined, 'GITHUB_APP_PEM');
      if (!id || !installation || !pem) {
        throw new InvalidArgumentError(
          'GITHUB_TOKEN (or GH_TOKEN) is required, or APP_ID, INSTALLATION_ID, and GITHUB_APP_PEM to mint one',
        );
      }
      token = await mintToken(id, installation, pem);
    }

    const root = context?.root;
    for (const pass of passesFor(modeF, keepPrs)) {
      logger.info(
        `dummy-agent: SCENARIOS=${pass.scenarios} SANDBOX=${pass.sandbox} KEEP_PRS=${pass.keepPrs}`,
      );
      await execute({
        command: HARNESS,
        env: {
          BASE_BRANCH: text(baseBranch, 'BASE_BRANCH') ?? 'main',
          EXPECTED_CODE_OWNER: text(undefined, 'GITHUB_USERNAME', 'EXPECTED_CODE_OWNER') ?? '',
          GH_TOKEN: token,
          GITHUB_REPOSITORY: repository,
          KEEP_PRS: String(pass.keepPrs),
          SANDBOX: String(pass.sandbox),
          SCENARIOS: pass.scenarios,
          TIMEOUT_MINUTES: text(timeoutMinutes, 'TIMEOUT_MINUTES'),
        },
        root,
      });
    }
    return {};
  },
});
