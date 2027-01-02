import {
  type ContainerHostModel,
  type ContainerHostParamsModel,
} from '@lib/backend/container/utils/ContainerHost/ContainerHost.models';

export type _ContainerHostParamsModel = ContainerHostParamsModel;

export type _ContainerHostModel = ContainerHostModel;

export type _CloudRunServiceModel = {
  metadata: { name: string };

  status?: { url?: string };
};
