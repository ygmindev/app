import { type ExecutionContextModel } from '@lib/model/orchestrator/ExecutionContext/ExecutionContext.models';
import { type PromptArrayModel } from '@lib/model/orchestrator/Prompt/Prompt.models';
import { type BootstrappableModel } from '@lib/shared/core/utils/Bootstrappable/Bootstrappable.models';

export type CliRegistryModel = {
  alias?: string;

  description?: string;

  kind?: 'task' | 'workflow';

  pathname: string;

  prompts?: PromptArrayModel<unknown>;

  func(params: unknown, context?: ExecutionContextModel): Promise<unknown>;
};

export type CliModel = BootstrappableModel & {
  aliases: Record<string, string>;

  registry: Record<string, CliRegistryModel>;

  register(name: string, params: CliRegistryModel): void;

  run(name?: string): Promise<void>;
};
