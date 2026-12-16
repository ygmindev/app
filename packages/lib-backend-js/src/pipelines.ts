import { buildPipelines } from '@tool/task/orchestrator/utils/buildPipelines/buildPipelines';

import { name as app } from '../package.json';

export const pipelines = buildPipelines({
  app,
  pipelines: [],
});
