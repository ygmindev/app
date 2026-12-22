import { codingAgentConfig } from '@lib/config/agent/codingAgent/codingAgent';
import { InvalidArgumentError } from '@lib/shared/core/errors/InvalidArgumentError/InvalidArgumentError';
import { UninitializedError } from '@lib/shared/core/errors/UninitializedError/UninitializedError';
import {
  type _CodingAgentModel,
  type _CodingAgentRunModel,
  type _CodingAgentRunParamsModel,
} from '@tool/task/agent/utils/CodingAgent/_CodingAgent.models';
import { runCommand } from '@tool/task/core/utils/runCommand/runCommand';

const SHELL_ALLOWED = [
  'git diff *',
  'git log *',
  'git show *',
  'git status *',
  'ls *',
  'pnpm run run lint *',
  'pnpm run run lintPython *',
  'pnpm run run test *',
  'pnpm run run testPython *',
  'pnpm run run typeCheck *',
  'pnpm run run typeCheckPython *',
  'rg *',
];

const CONFIG = {
  permissions: [
    { action: 'external_directory', effect: 'deny', resource: '*' },
    { action: 'execute', effect: 'deny', resource: '*' },
    { action: 'question', effect: 'deny', resource: '*' },
    { action: 'webfetch', effect: 'deny', resource: '*' },
    { action: 'websearch', effect: 'deny', resource: '*' },
    { action: 'read', effect: 'deny', resource: '*.env' },
    { action: 'read', effect: 'deny', resource: '*.env.*' },
    { action: 'read', effect: 'allow', resource: '*.env.public' },
    { action: 'shell', effect: 'deny', resource: '*' },
    ...SHELL_ALLOWED.map((resource) => ({ action: 'shell', effect: 'allow', resource })),
  ],
};

const providerEnv = (model: string): Record<string, string> => {
  const { providers } = codingAgentConfig.params();
  const provider = providers[model.split('/')[0]];
  if (!provider) {
    const supported = Object.keys(providers).join(', ');
    throw new InvalidArgumentError(
      `model must be <provider>/<model> with a provider of: ${supported}; got ${model}`,
    );
  }
  return Object.fromEntries(
    Object.entries(provider.env).map(([key, source]) => {
      const value = process.env[source];
      if (!value) throw new UninitializedError(source);
      return [key, value];
    }),
  );
};

export class _CodingAgent implements _CodingAgentModel {
  defaultModel = codingAgentConfig.params().defaultModel;

  run = async ({
    env,
    model,
    prompt,
    root,
    timeout,
  }: _CodingAgentRunParamsModel): Promise<_CodingAgentRunModel> => {
    const { args, command } = codingAgentConfig.params().command({ model });
    const { isSuccess, output } = await runCommand({
      args,
      command,
      env: {
        ...env,
        ...providerEnv(model),
        OPENCODE_CONFIG_CONTENT: JSON.stringify(CONFIG),
      },
      input: prompt,
      isEnvIsolated: true,
      root,
      timeout,
    });
    return { isSuccess, output };
  };
}
