export type _CodingAgentRunParamsModel = {
  env: Record<string, string | undefined>;

  model: string;

  prompt: string;

  root: string;

  timeout: number;
};

export type _CodingAgentRunModel = {
  isSuccess: boolean;

  output: string;
};

export type _CodingAgentModel = {
  defaultModel: string;

  run(params: _CodingAgentRunParamsModel): Promise<_CodingAgentRunModel>;
};
