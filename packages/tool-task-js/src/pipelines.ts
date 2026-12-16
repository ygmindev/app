import { PING } from '@lib/shared/http/http.constants';
import { pingWorkflow } from '@tool/task/dev/workflows/pingWorkflow/pingWorkflow';
import { buildPipelines } from '@tool/task/orchestrator/utils/buildPipelines/buildPipelines';

import { name as app } from '../package.json';

export const pipelines = buildPipelines({
  app,
  pipelines: [
    {
      name: PING,
      workflows: [pingWorkflow],
    },
  ],
});
