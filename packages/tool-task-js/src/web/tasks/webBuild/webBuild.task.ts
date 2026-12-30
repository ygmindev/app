import { Environment } from '@lib/backend/environment/utils/Environment/Environment';
import { fromWorking } from '@lib/backend/file/utils/fromWorking/fromWorking';
import { DIST_DIR } from '@lib/config/file/file.constants';
import { Container } from '@lib/shared/core/utils/Container/Container';
import { ENVIRONMENT } from '@lib/shared/environment/environment.constants';
import { PLATFORM } from '@lib/shared/platform/platform.constants';
import { appPrompt } from '@tool/task/core/utils/appPrompt/appPrompt';
import { buildTask } from '@tool/task/core/utils/buildTask/buildTask';
import { staticServer } from '@tool/task/web/tasks/staticServer/staticServer.task';
import { _webBuild } from '@tool/task/web/tasks/webBuild/_webBuild';
import { WEB_BUILD } from '@tool/task/web/tasks/webBuild/webBuild.constants';
import {
  type WebBuildModel,
  type WebBuildParamsModel,
} from '@tool/task/web/tasks/webBuild/webBuild.models';

export const webBuild = buildTask<WebBuildParamsModel, WebBuildModel>({
  alias: 'wb',

  context: {
    environment: ENVIRONMENT.PRODUCTION,
    overrides: {
      ENV_PLATFORM: PLATFORM.WEB,
    },
  },

  name: WEB_BUILD,

  prompts: [appPrompt()],

  task: async (params, context) => {
    const environment = Container.get(Environment);
    const { bundleConfig } = await import(
      `@lib/config/node/bundle/bundle.${environment.variables.ENV_PLATFORM}`
    );
    await _webBuild({ bundle: bundleConfig.config({ outDirname: fromWorking(DIST_DIR) }) });
    await staticServer({ pathname: fromWorking(DIST_DIR, 'client') });
    return {};
  },
});
