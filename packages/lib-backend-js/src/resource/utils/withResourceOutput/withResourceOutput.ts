import { withQueryOutput } from '@lib/backend/resource/utils/withQueryOutput/withQueryOutput';
import {
  type WithResourceOutputModel,
  type WithResourceOutputParamsModel,
} from '@lib/backend/resource/utils/withResourceOutput/withResourceOutput.models';
import { ACCESS_LEVEL } from '@lib/model/auth/Access/Access.constants';
import { ResourceOutput } from '@lib/model/resource/ResourceOutput/ResourceOutput';
import { type RESOURCE_METHOD_TYPE } from '@lib/shared/resource/resource.models';
import { getOperationType } from '@lib/shared/resource/utils/getOperationType/getOperationType';

export const withResourceOutput =
  <TMethod extends RESOURCE_METHOD_TYPE, TType, TRoot = undefined>({
    access = ACCESS_LEVEL.RESTRICTED,
    method,
    name,
    operation,
    Resource,
    RootResource,
    topic,
  }: WithResourceOutputParamsModel<TMethod, TType, TRoot>): WithResourceOutputModel =>
  (target, propertyKey, descriptor) => {
    const nameF = `${name}${method}`;
    const OutputF = ResourceOutput({ method, name: nameF, Resource, RootResource });
    withQueryOutput({
      access,
      name: nameF,
      operation: operation ?? getOperationType(method),
      Resource: () => OutputF ?? Boolean,
      topic,
    })(target, propertyKey, descriptor);
  };
