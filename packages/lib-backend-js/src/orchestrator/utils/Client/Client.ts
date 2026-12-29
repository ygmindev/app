import { withContainer } from '@lib/backend/core/utils/withContainer/withContainer';
import { _Client } from '@lib/backend/orchestrator/utils/Client/_Client';
import {
  type ClientModel,
  type ClientParamsModel,
} from '@lib/backend/orchestrator/utils/Client/Client.models';

@withContainer()
export class Client extends _Client implements ClientModel {
  constructor(params: ClientParamsModel = {}) {
    super(params);
  }
}
