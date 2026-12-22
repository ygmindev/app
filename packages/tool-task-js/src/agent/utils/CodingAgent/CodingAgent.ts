import { codingAgentConfig } from '@lib/config/agent/codingAgent/codingAgent';
import { _CodingAgent } from '@tool/task/agent/utils/CodingAgent/_CodingAgent';
import {
  CODING_AGENT_ENV_KEYS,
  CODING_AGENT_HOME_PREFIX,
} from '@tool/task/agent/utils/CodingAgent/CodingAgent.constants';
import {
  type CodingAgentModel,
  type CodingAgentRunModel,
  type CodingAgentRunParamsModel,
} from '@tool/task/agent/utils/CodingAgent/CodingAgent.models';
import { mkdtempSync } from 'fs';
import pick from 'lodash/pick';
import { tmpdir } from 'os';
import { join } from 'path';
import { stripVTControlCharacters } from 'util';

export class CodingAgent implements CodingAgentModel {
  protected _agent = new _CodingAgent();

  protected _home = mkdtempSync(join(tmpdir(), CODING_AGENT_HOME_PREFIX));

  run = async ({
    model = this._agent.defaultModel,
    prompt,
    root,
    timeout = codingAgentConfig.params().timeout,
  }: CodingAgentRunParamsModel): Promise<CodingAgentRunModel> => {
    const { isSuccess, output } = await this._agent.run({
      env: { ...pick(process.env, CODING_AGENT_ENV_KEYS), HOME: this._home, NO_COLOR: '1' },
      model,
      prompt,
      root,
      timeout,
    });
    return { isSuccess, model, output: stripVTControlCharacters(output) };
  };
}
