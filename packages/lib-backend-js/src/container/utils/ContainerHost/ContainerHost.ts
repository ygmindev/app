import { _ContainerHost } from '@lib/backend/container/utils/ContainerHost/_ContainerHost';
import {
  type ContainerHostModel,
  type ContainerHostParamsModel,
} from '@lib/backend/container/utils/ContainerHost/ContainerHost.models';

export class ContainerHost extends _ContainerHost implements ContainerHostModel {
  constructor(params: ContainerHostParamsModel = {}) {
    super(params);
  }
}
