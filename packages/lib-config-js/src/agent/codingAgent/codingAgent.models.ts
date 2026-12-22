import { type EnvironmentConfigModel } from '@lib/config/environment/environment.models';

export type CodingAgentCommandModel = {
  args: Array<string>;

  command: string;
};

export type CodingAgentCommandParamsModel = {
  model: string;
};

export type CodingAgentProviderModel = {
  env: Record<string, keyof EnvironmentConfigModel>;
};

export type CodingAgentConfigModel = {
  defaultModel: string;

  providers: Partial<Record<string, CodingAgentProviderModel>>;

  timeout: number;

  command(params: CodingAgentCommandParamsModel): CodingAgentCommandModel;
};
