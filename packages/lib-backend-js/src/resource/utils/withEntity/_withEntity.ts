import {
  type _WithEntityModel,
  type _WithEntityParamsModel,
} from '@lib/backend/resource/utils/withEntity/_withEntity.models';
import { ENTITY_SCHEMA_TYPE } from '@lib/backend/resource/utils/withEntity/withEntity.constants';
import { type ClassModel } from '@lib/shared/core/core.models';
import { Embeddable, Entity, Index, Unique } from '@mikro-orm/decorators/legacy';
import { InputType, ObjectType } from 'type-graphql';

export const _withEntity = <TType extends unknown>({
  indices = [],
  isAbstract = false,
  isDatabase = false,
  isEmbeddable = false,
  name,
  schemaType,
}: _WithEntityParamsModel<TType> = {}): _WithEntityModel =>
  ((target: TType) => {
    const cls = target as ClassModel;
    const nameF = name ?? (target as ClassModel).name;
    name && Object.defineProperty(cls, 'name', { configurable: true, value: name });

    if (schemaType) {
      switch (schemaType) {
        case ENTITY_SCHEMA_TYPE.INPUT: {
          InputType(`${nameF}Input`)(cls);
          break;
        }
      }
    } else {
      ObjectType(nameF)(cls);
      InputType(`${nameF}Input`)(cls);
    }

    let BaseF = target;
    if (isDatabase) {
      const options = {
        abstract: isAbstract,
        className: nameF,
        collection: nameF,
        tableName: nameF,
      };
      const Base = (isEmbeddable ? Embeddable : Entity)(options)(cls);
      isEmbeddable && (BaseF = Base as TType);
      for (const { isUnique, keys, type } of indices) {
        const properties = keys as Array<never>;
        const decorator = isUnique
          ? Unique({
              options: {
                partialFilterExpression: Object.fromEntries(
                  keys.map((key) => [key, { $exists: true }]),
                ),
              },
              properties,
            })
          : Index({ properties, type });
        BaseF = decorator(BaseF as unknown as ClassModel) as TType;
      }
    }

    return BaseF;
  }) as _WithEntityModel;
