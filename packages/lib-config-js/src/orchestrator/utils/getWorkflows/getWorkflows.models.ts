import { type OrchestratorConfigModel } from '@lib/config/orchestrator/orchestrator.models';

export type GetWorkflowsModel = OrchestratorConfigModel['pipelines'][number]['workflows'];
