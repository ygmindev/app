import { FIELD_RELATION } from '@lib/backend/resource/utils/withField/withField.constants';
import {
  type WithManyToOneFieldModel,
  type WithManyToOneFieldParamsModel,
} from '@lib/backend/resource/utils/withManyToOneField/withManyToOneField.models';
import { withRefField } from '@lib/backend/resource/utils/withRefField/withRefField';

export const withManyToOneField =
  <TType extends unknown>({
    isDatabase = true,
    isOptional = true,
    Resource,
  }: WithManyToOneFieldParamsModel<TType>): WithManyToOneFieldModel =>
  (target, propertyKey) =>
    withRefField({
      isDatabase,
      isOptional,
      relation: FIELD_RELATION.MANY_TO_ONE,
      Resource,
    })(target, propertyKey);
