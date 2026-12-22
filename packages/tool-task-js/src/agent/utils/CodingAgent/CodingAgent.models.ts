import {
  type _CodingAgentRunModel,
  type _CodingAgentRunParamsModel,
} from '@tool/task/agent/utils/CodingAgent/_CodingAgent.models';

export type CodingAgentRunParamsModel = Pick<_CodingAgentRunParamsModel, 'prompt' | 'root'> &
  Partial<Pick<_CodingAgentRunParamsModel, 'model' | 'timeout'>>;

export type CodingAgentRunModel = _CodingAgentRunModel & {
  model: string;
};

export type CodingAgentModel = {
  run(params: CodingAgentRunParamsModel): Promise<CodingAgentRunModel>;
};
