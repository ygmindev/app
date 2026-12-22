export type CodingAgentCommandModel = {
  args: Array<string>;

  command: string;
};

export type CodingAgentCommandParamsModel = {
  model: string;
};

export type CodingAgentConfigModel = {
  defaultModel: string;

  timeout: number;

  command(params: CodingAgentCommandParamsModel): CodingAgentCommandModel;
};
