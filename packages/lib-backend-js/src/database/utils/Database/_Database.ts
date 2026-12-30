import {
  type _DatabaseModel,
  type GetRepositoryParamsModel,
} from '@lib/backend/database/utils/Database/_Database.models';
import { type RepositoryModel } from '@lib/backend/database/utils/Database/Database.models';
import { mongoFilter } from '@lib/backend/database/utils/mongoFilter/mongoFilter';
import { _database } from '@lib/config/database/_database';
import {
  type _DatabaseConfigModel,
  type DatabaseConfigModel,
} from '@lib/config/database/database.models';
import { type EntityResourceModel } from '@lib/model/resource/EntityResource/EntityResource.models';
import { FILTER_COMBINATION } from '@lib/model/resource/Filter/Filter.constants';
import { type ResourceOutputModel } from '@lib/model/resource/ResourceOutput/ResourceOutput.models';
import { type ClassModel, type PartialArrayModel } from '@lib/shared/core/core.models';
import { DuplicateError } from '@lib/shared/core/errors/DuplicateError/DuplicateError';
import { InvalidArgumentError } from '@lib/shared/core/errors/InvalidArgumentError/InvalidArgumentError';
import { NotFoundError } from '@lib/shared/core/errors/NotFoundError/NotFoundError';
import { UninitializedError } from '@lib/shared/core/errors/UninitializedError/UninitializedError';
import { Bootstrappable } from '@lib/shared/core/utils/Bootstrappable/Bootstrappable';
import { cleanObject } from '@lib/shared/core/utils/cleanObject/cleanObject';
import { filterNil } from '@lib/shared/core/utils/filterNil/filterNil';
import { isArray } from '@lib/shared/core/utils/isArray/isArray';
import { isEmpty } from '@lib/shared/core/utils/isEmpty/isEmpty';
import { ObjectId } from '@lib/shared/data/utils/ObjectId/ObjectId';
import { type RESOURCE_METHOD_TYPE } from '@lib/shared/resource/resource.models';
import {
  type EntityMetadata,
  type EntityName,
  type FilterQuery,
  type FindOptions,
  QueryOrder,
  ReferenceKind,
  wrap,
} from '@mikro-orm/core';
import {
  type EntityManager,
  type FindOneOptions,
  MikroORM,
  type Primary,
  type RequiredEntityData,
} from '@mikro-orm/mongodb';
import forEach from 'lodash/forEach';
import isNil from 'lodash/isNil';
import toString from 'lodash/toString';
import {
  type Collection,
  type Document,
  type Filter,
  type MatchKeysAndValues,
  type MongoError,
} from 'mongodb';

const normalize = <TType extends unknown>(
  params?: Partial<TType> | null,
): Partial<TType> | undefined => {
  if (isNil(params)) return undefined;
  const result = params as Partial<EntityResourceModel>;
  if (result.id) {
    result._id = result.id;
    delete result.id;
  }
  return result as Partial<TType>;
};

const ensureObjectId = (id: string | ObjectId): string => {
  return (id
    ? typeof id === 'string'
      ? new ObjectId(id)
      : id
    : new ObjectId()) as unknown as string;
};

const removeWithChildren = async (
  em: EntityManager,
  meta: EntityMetadata,
  ids: Array<ObjectId>,
  visited: Set<string> = new Set(),
): Promise<void> => {
  const idsF = ids.filter((id) => !visited.has(`${meta.className}.${id.toString()}`));
  if (!idsF.length) return;
  idsF.forEach((id) => visited.add(`${meta.className}.${id.toString()}`));

  for (const { kind, mappedBy, orphanRemoval, targetMeta } of meta.relations) {
    if (kind === ReferenceKind.ONE_TO_MANY && orphanRemoval && targetMeta) {
      const [field] = targetMeta.properties[mappedBy as string].fieldNames;
      const children = await em
        .getCollection<Document>(targetMeta.class)
        .find({ [field]: { $in: idsF } }, { projection: { _id: 1 } })
        .toArray();
      await removeWithChildren(
        em,
        targetMeta,
        children.map((v) => v._id as ObjectId),
        visited,
      );
    }
  }
  await em.getCollection<Document>(meta.class).deleteMany({ _id: { $in: idsF } });
};

export class _Database extends Bootstrappable implements _DatabaseModel {
  protected config: _DatabaseConfigModel;
  protected orm?: MikroORM;

  constructor(config: DatabaseConfigModel) {
    super();
    this.config = _database(config);
  }

  async flush(): Promise<void> {
    await this.getEntityManager().flush();
  }

  getEntityManager = (): EntityManager => {
    const em = this.orm?.em;
    if (em) {
      return em.fork();
    }
    throw new UninitializedError('database');
  };

  getRepositories = (): Array<string> => {
    return this.orm ? Object.keys(this.orm.getMetadata().getAll()) : [];
  };

  getRepository = <TType extends unknown>({
    name,
  }: GetRepositoryParamsModel<TType>): RepositoryModel<TType> => {
    const getCollection = (): Collection<TType & Document> => {
      const em = this.getEntityManager();
      const collection = em.getCollection(name);
      return collection as unknown as Collection<TType & Document>;
    };

    const entityName = name as unknown as EntityName<NonNullable<TType>>;
    const implementation: RepositoryModel<TType> = {
      clear: async () => {
        await this.getEntityManager().getRepository(entityName).nativeDelete({});
      },

      collection: getCollection,

      count: async (params) =>
        this.getEntityManager()
          .getRepository(entityName)
          .count(
            params
              ? mongoFilter<TType>(params).reduce(
                  (result, v) => ({ ...result, [v.field]: { [v.condition]: v.value } }),
                  {},
                )
              : undefined,
          ),

      create: async ({ form, options } = {}) => {
        try {
          const em = this.getEntityManager();
          const formF = cleanObject(form);
          const result = em.create(
            entityName,
            this.hydrate(name, formF) as unknown as RequiredEntityData<
              NonNullable<TType>,
              never,
              false
            >,
            { persist: true },
          );
          options?.isFlush !== false && (await em.persist(result).flush());
          return { result: normalize(result) };
        } catch (e) {
          switch ((e as MongoError).code as unknown as number) {
            case 11000:
              throw new DuplicateError(toString(name));
            default:
              throw e;
          }
        }
      },

      createMany: async ({ form, options } = {}) => {
        const em = this.getEntityManager();
        const result = await Promise.all(
          form?.map(
            async (v) =>
              (await implementation.create({ form: v, options: { isFlush: false } })).result,
          ) ?? [],
        );
        options?.isFlush !== false && (await em.persist(result).flush());
        return { result: filterNil(result.map(normalize)) };
      },

      flush: async () => {
        await this.getEntityManager().flush();
      },

      get: async ({ filter, id, options } = {}) => {
        const em = this.getEntityManager();
        const filterF = mongoFilter<TType>({ filter, id }).reduce(
          (result, v) => ({ ...result, [v.field]: { [v.condition]: v.value } }),
          {} as FilterQuery<NoInfer<NonNullable<TType>>>,
        );
        const result = await em.findOne(
          entityName,
          (isEmpty(filterF) ? { $expr: { $eq: [1, 1] } } : filterF) as never,
          options &&
            ({ populate: options.populate ?? undefined } as FindOneOptions<
              NonNullable<TType>,
              string,
              '*',
              never
            >),
        );
        return {
          result: result
            ? (normalize(wrap(result).toJSON() as unknown as Partial<TType>) as Partial<TType>)
            : undefined,
        };
      },

      getMany: async ({ filter, id, options } = {}) => {
        const isCursor = options?.cursor;
        const isOffset = options?.page;
        if (isCursor && isOffset) {
          throw new InvalidArgumentError('cursor and page cannot be used together');
        }
        const orderBy = options?.sortBy?.map(({ key, order }) => ({
          [key]: order === false ? QueryOrder.DESC : QueryOrder.ASC,
        }));
        if (isCursor) {
          return {
            result: { items: [] },
          };
        }
        const em = this.getEntityManager();
        const filters = mongoFilter<TType>({ filter, id });
        const filterF =
          options?.combination === FILTER_COMBINATION.OR
            ? { $or: filters.map((v) => ({ [v.field]: { [v.condition]: v.value } })) }
            : filters.reduce(
                (result, v) => ({ ...result, [v.field]: { [v.condition]: v.value } }),
                {},
              );
        const result = await em.find(
          entityName,
          filterF,
          options &&
            ({ limit: options.limit, orderBy, populate: options.populate } as FindOptions<
              NonNullable<TType>,
              string,
              '*',
              never
            >),
        );
        return {
          result: {
            // items: filterNil(result.map(normalize)) as PartialArrayModel<TType>,
            items: result.map((entity) =>
              normalize(wrap(entity).toJSON() as unknown as Partial<TType>),
            ) as PartialArrayModel<TType>,
          },
        };
      },

      name,

      remove: async ({ filter, id } = {}) => {
        const filters = mongoFilter<TType>({ filter, id });
        // An empty filter matches everything, use `clear` to remove a whole collection
        if (isEmpty(filters)) throw new InvalidArgumentError('remove needs an id or a filter');
        const em = this.getEntityManager();
        const filterF = filters.reduce(
          (result, v) => ({ ...result, [v.field]: { [v.condition]: v.value } }),
          {} as FilterQuery<NoInfer<NonNullable<TType>>>,
        );
        const items = await em.find(entityName, filterF);
        await removeWithChildren(
          em,
          em.getMetadata().get(entityName) as EntityMetadata,
          items.map((v) => new ObjectId(toString((v as unknown as EntityResourceModel)._id))),
        );
        return { result: true };
      },

      subscribe: async (params) => {
        // TODO: implement subscribe?
        return { result: {} };
      },

      update: async ({ id, options, update } = {}) => {
        const updateF = cleanObject(update);
        const collection = getCollection();
        try {
          const result = await collection.findOneAndUpdate(
            { _id: new ObjectId(id) } as Filter<TType & Document>,
            { $set: updateF as MatchKeysAndValues<TType & Document> },
            { returnDocument: 'after', upsert: options?.isUpsert },
          );
          return { result } as ResourceOutputModel<RESOURCE_METHOD_TYPE.UPDATE, TType>;
        } catch (e) {
          if (((e as MongoError).code as unknown as number) === 11000) {
            throw new DuplicateError(toString(name));
          }
          throw e;
        }
      },
      updateMany: async ({ filter, id, options, update } = {}) => {
        const filterF = mongoFilter<TType>({ filter, id }).reduce(
          (result, v) => ({ ...result, [v.field]: { [v.condition]: v.value } }),
          {} as FilterQuery<NoInfer<NonNullable<TType>>>,
        );
        const updateF = cleanObject(update);
        const collection = getCollection();
        const result = await collection.updateMany(filterF as Filter<TType & Document>, {
          $set: updateF as MatchKeysAndValues<TType & Document>,
        });
        return {
          result: result.acknowledged && (result.modifiedCount ?? 0) > 0,
        } as ResourceOutputModel<RESOURCE_METHOD_TYPE.UPDATE_MANY, TType>;
      },
    };
    return implementation;
  };

  hydrate = <TType extends unknown>(
    name: string | ClassModel<TType>,
    form?: Partial<TType>,
    isLeaf?: boolean,
  ): Partial<TType> => {
    if (!form) throw new NotFoundError('form');
    const em = this.getEntityManager();

    if (isLeaf) {
      const entity = em.create(name as EntityName<object>, {}) as EntityResourceModel;
      wrap(entity).assign(form, { em, mergeEmbeddedProperties: true, mergeObjectProperties: true });
      entity._id = ensureObjectId(entity._id);
      return entity as unknown as Partial<TType>;
    }

    const formF = { ...form } as Record<string, unknown>;
    const meta = em.getMetadata().get(name as EntityName<Record<string, unknown>>);
    forEach(meta.properties, (prop) => {
      const value = formF[prop.name];
      if (isNil(value)) return;
      switch (prop.kind) {
        case ReferenceKind.EMBEDDED:
        case ReferenceKind.ONE_TO_MANY:
        case ReferenceKind.MANY_TO_MANY: {
          if (isArray(value)) {
            formF[prop.name] = value.map((v) =>
              value instanceof ObjectId
                ? em.getReference(prop.type as unknown as EntityName<object>, v as Primary<object>)
                : this.hydrate(prop.type, v as string),
            );
          }
          break;
        }
        case ReferenceKind.MANY_TO_ONE: {
          formF[prop.name] =
            value instanceof ObjectId || typeof value === 'string'
              ? em.getReference(
                  prop.type as unknown as EntityName<object>,
                  new ObjectId(value.toString()) as unknown as Primary<object>,
                )
              : this.hydrate(prop.type, value as Partial<TType>);
          break;
        }
      }
    });

    const entity = em.create(name as EntityName<object>, formF) as EntityResourceModel;
    entity._id = ensureObjectId(entity._id as string);
    return entity as unknown as Partial<TType>;
  };

  async isConnected(): Promise<boolean> {
    return this.orm?.em?.getConnection().isConnected() ?? false;
  }

  async onCleanUp(): Promise<void> {
    await this.getEntityManager().getConnection()?.close();
  }

  async onInitialize(): Promise<void> {
    this.orm = await MikroORM.init(this.config);
  }
}
