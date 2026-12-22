import { FIELD_RELATION } from '@lib/backend/resource/utils/withField/withField.constants';
import {
  type WithOneToOneFieldModel,
  type WithOneToOneFieldParamsModel,
} from '@lib/backend/resource/utils/withOneToOneField/withOneToOneField.models';
import { withRefField } from '@lib/backend/resource/utils/withRefField/withRefField';

export const withOneToOneField =
  <TType extends unknown>({
    isDatabase = true,
    isOptional = true,
    Resource,
    root,
  }: WithOneToOneFieldParamsModel<TType>): WithOneToOneFieldModel =>
  (target, propertyKey) =>
    withRefField({
      isDatabase,
      isOptional,
      relation: FIELD_RELATION.ONE_TO_ONE,
      Resource,
      root,
    })(target, propertyKey);
