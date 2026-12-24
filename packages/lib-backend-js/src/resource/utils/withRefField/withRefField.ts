import { withField } from '@lib/backend/resource/utils/withField/withField';
import {
  type WithRefFieldModel,
  type WithRefFieldParamsModel,
} from '@lib/backend/resource/utils/withRefField/withRefField.models';

export const withRefField =
  <TType extends unknown>({
    isArray = false,
    isCascade,
    isDatabase = false,
    isOptional = true,
    relation,
    Resource,
    root,
  }: WithRefFieldParamsModel<TType>): WithRefFieldModel =>
  (target, propertyKey) =>
    withField({
      isArray,
      isCascade,
      isDatabase,
      isOptional,
      relation,
      Resource,
      root,
    })(target, propertyKey);
