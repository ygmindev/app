import { buildPipelines } from '@tool/task/orchestrator/utils/buildPipelines/buildPipelines';
import { webDev } from '@tool/task/web/workflows/webDev/webDev';
import { WEB_DEV } from '@tool/task/web/workflows/webDev/webDev.constants';

import { name as app } from '../package.json';

export const pipelines = buildPipelines({
  app,
  pipelines: [
    {
      name: WEB_DEV,
      workflows: [webDev],
    },
  ],
});
