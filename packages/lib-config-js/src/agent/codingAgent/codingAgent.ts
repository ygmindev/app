import { type CodingAgentConfigModel } from '@lib/config/agent/codingAgent/codingAgent.models';
import { Config } from '@lib/config/utils/Config/Config';

const PACKAGE = '@opencode/cli';
const VERSION = '2.6.7';

export const codingAgentConfig = new Config<CodingAgentConfigModel>({
  params: () => ({
    command: ({ model }) => ({
      args: [
        `--package=${PACKAGE}@${VERSION}`,
        `--allow-build=${PACKAGE}`,
        'dlx',
        'opencode',
        'run',
        '--standalone',
        '--model',
        model,
      ],
      command: 'pnpm',
    }),

    defaultModel: 'openrouter/z-ai/glm-5.3:free',

    providers: {
      litellm: {
        env: { LITELLM_API_KEY: 'LITELLM_SECRET', LITELLM_BASE_URL: 'LITELLM_PROXY_URL' },
      },
      openrouter: { env: { OPENROUTER_API_KEY: 'SERVER_APP_OPENROUTER_SECRET' } },
    },

    timeout: 20 * 60 * 1000,
  }),
});
