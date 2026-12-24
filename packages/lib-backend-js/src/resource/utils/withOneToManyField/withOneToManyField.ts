import { FIELD_RELATION } from '@lib/backend/resource/utils/withField/withField.constants';
import {
  type WithOneToManyFieldModel,
  type WithOneToManyFieldParamsModel,
} from '@lib/backend/resource/utils/withOneToManyField/withOneToManyField.models';
import { withRefField } from '@lib/backend/resource/utils/withRefField/withRefField';

export const withOneToManyField =
  <TType extends unknown>({
    isCascade,
    isDatabase = true,
    isOptional = true,
    Resource,
    root,
  }: WithOneToManyFieldParamsModel<TType>): WithOneToManyFieldModel =>
  (target, propertyKey) =>
    withRefField({
      isArray: true,
      isCascade,
      isDatabase,
      isOptional,
      relation: FIELD_RELATION.ONE_TO_MANY,
      Resource,
      root,
    })(target, propertyKey);
