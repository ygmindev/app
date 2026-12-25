import { withContext } from '@lib/backend/http/utils/withContext/withContext';
import { withResolver } from '@lib/backend/http/utils/withResolver/withResolver';
import {
  type CreateResourceResolverModel,
  type CreateResourceResolverParamsModel,
} from '@lib/backend/resource/utils/createResourceResolver/createResourceResolver.models';
import { withAuthorizer } from '@lib/backend/resource/utils/withAuthorizer/withAuthorizer';
import { withResourceInput } from '@lib/backend/resource/utils/withResourceInput/withResourceInput';
import { withResourceOutput } from '@lib/backend/resource/utils/withResourceOutput/withResourceOutput';
import { withRoot } from '@lib/backend/resource/utils/withRoot/withRoot';
import { type RequestContextModel } from '@lib/config/api/api.models';
import { ACCESS_LEVEL } from '@lib/model/auth/Access/Access.constants';
import { type ResourceModel } from '@lib/model/resource/Resource/Resource.models';
import { type ResourceInputModel } from '@lib/model/resource/ResourceInput/ResourceInput.models';
import { type ResourceOutputModel } from '@lib/model/resource/ResourceOutput/ResourceOutput.models';
import { type PrototypeModel } from '@lib/shared/core/core.models';
import { NotImplementedError } from '@lib/shared/core/errors/NotImplementedError/NotImplementedError';
import { Container } from '@lib/shared/core/utils/Container/Container';
import { withCondition } from '@lib/shared/core/utils/withCondition/withCondition';
import { RESOURCE_METHOD_TYPE } from '@lib/shared/resource/resource.models';

export const createResourceResolver = <TType extends ResourceModel, TRoot = undefined>({
  access = { default: ACCESS_LEVEL.PROTECTED },
  authorizer,
  name,
  Resource,
  ResourceImplementation,
  RootResource,
}: CreateResourceResolverParamsModel<TType, TRoot>): CreateResourceResolverModel<TType, TRoot> => {
  const { create, createMany, get, getMany, remove, search, subscribe, update, updateMany } =
    ResourceImplementation.prototype;

  const createExists = create !== undefined;
  const createManyExists = createMany !== undefined;
  const getExists = get !== undefined;
  const getManyExists = getMany !== undefined;
  const updateExists = update !== undefined;
  const updateManyExists = updateMany !== undefined;
  const removeExists = remove !== undefined;
  const searchExists = search !== undefined;
  const subscribeExists = subscribe !== undefined;

  @withResolver()
  class ResourceResolver implements PrototypeModel<CreateResourceResolverModel<TType, TRoot>> {
    protected _implementation = Container.get(ResourceImplementation);

    name: string = name;

    @withCondition(
      () => createExists,
      () => [
        withAuthorizer({
          authorizer:
            authorizer?.default ?? authorizer?.write ?? authorizer?.[RESOURCE_METHOD_TYPE.CREATE],
        }),
        withResourceOutput({
          access: access?.default ?? access?.write ?? access?.[RESOURCE_METHOD_TYPE.CREATE],
          method: RESOURCE_METHOD_TYPE.CREATE,
          name,
          Resource,
          RootResource,
        }),
      ],
    )
    async create(
      @withCondition(
        () => createExists,
        () =>
          withResourceInput({
            method: RESOURCE_METHOD_TYPE.CREATE,
            name,
            Resource,
          }),
      )
      input: ResourceInputModel<RESOURCE_METHOD_TYPE.CREATE, TType, TRoot> = {},
      @withContext()
      context?: RequestContextModel,
    ): Promise<ResourceOutputModel<RESOURCE_METHOD_TYPE.CREATE, TType, TRoot>> {
      if (this._implementation.create) {
        return this._implementation.create(input, context);
      }
      throw new NotImplementedError(RESOURCE_METHOD_TYPE.CREATE);
    }

    @withCondition(
      () => createManyExists,
      () => [
        withAuthorizer({
          authorizer:
            authorizer?.default ??
            authorizer?.write ??
            authorizer?.[RESOURCE_METHOD_TYPE.CREATE_MANY],
        }),
        withResourceOutput({
          access: access?.default ?? access?.write ?? access?.[RESOURCE_METHOD_TYPE.CREATE_MANY],
          method: RESOURCE_METHOD_TYPE.CREATE_MANY,
          name,
          Resource,
          RootResource,
        }),
      ],
    )
    async createMany(
      @withCondition(
        () => createManyExists,
        () =>
          withResourceInput({
            method: RESOURCE_METHOD_TYPE.CREATE_MANY,
            name,
            Resource,
          }),
      )
      input: ResourceInputModel<RESOURCE_METHOD_TYPE.CREATE_MANY, TType, TRoot> = {},
      @withContext()
      context?: RequestContextModel,
    ): Promise<ResourceOutputModel<RESOURCE_METHOD_TYPE.CREATE_MANY, TType, TRoot>> {
      if (this._implementation.createMany) {
        return this._implementation.createMany(input, context);
      }
      throw new NotImplementedError(RESOURCE_METHOD_TYPE.CREATE_MANY);
    }

    @withCondition(
      () => getExists,
      () => [
        withAuthorizer({
          authorizer:
            authorizer?.default ?? authorizer?.read ?? authorizer?.[RESOURCE_METHOD_TYPE.GET],
        }),
        withResourceOutput({
          access: access?.default ?? access?.read ?? access?.[RESOURCE_METHOD_TYPE.GET],
          method: RESOURCE_METHOD_TYPE.GET,
          name,
          Resource,
          RootResource,
        }),
      ],
    )
    async get(
      @withCondition(
        () => getExists,
        () => withResourceInput({ method: RESOURCE_METHOD_TYPE.GET, name, Resource }),
      )
      input: ResourceInputModel<RESOURCE_METHOD_TYPE.GET, TType, TRoot> = {},
      @withContext()
      context?: RequestContextModel,
    ): Promise<ResourceOutputModel<RESOURCE_METHOD_TYPE.GET, TType, TRoot>> {
      if (this._implementation.get) {
        return this._implementation.get(input, context);
      }
      throw new NotImplementedError(RESOURCE_METHOD_TYPE.GET);
    }

    @withCondition(
      () => getManyExists,
      () => [
        withAuthorizer({
          authorizer:
            authorizer?.default ?? authorizer?.read ?? authorizer?.[RESOURCE_METHOD_TYPE.GET_MANY],
        }),
        withResourceOutput({
          access: access?.default ?? access?.read ?? access?.[RESOURCE_METHOD_TYPE.GET_MANY],
          method: RESOURCE_METHOD_TYPE.GET_MANY,
          name,
          Resource,
          RootResource,
        }),
      ],
    )
    async getMany(
      @withCondition(
        () => getManyExists,
        () => withResourceInput({ method: RESOURCE_METHOD_TYPE.GET_MANY, name, Resource }),
      )
      input: ResourceInputModel<RESOURCE_METHOD_TYPE.GET_MANY, TType, TRoot> = {},
      @withContext()
      context?: RequestContextModel,
    ): Promise<ResourceOutputModel<RESOURCE_METHOD_TYPE.GET_MANY, TType, TRoot>> {
      if (this._implementation.getMany) {
        return this._implementation.getMany(input, context);
      }
      throw new NotImplementedError(RESOURCE_METHOD_TYPE.GET_MANY);
    }

    @withCondition(
      () => removeExists,
      () => [
        withAuthorizer({
          authorizer:
            authorizer?.default ?? authorizer?.write ?? authorizer?.[RESOURCE_METHOD_TYPE.REMOVE],
        }),
        withResourceOutput({
          access: access?.default ?? access?.write ?? access?.[RESOURCE_METHOD_TYPE.REMOVE],
          method: RESOURCE_METHOD_TYPE.REMOVE,
          name,
          Resource,
          RootResource,
        }),
      ],
    )
    async remove(
      @withCondition(
        () => removeExists,
        () => withResourceInput({ method: RESOURCE_METHOD_TYPE.REMOVE, name, Resource }),
      )
      input: ResourceInputModel<RESOURCE_METHOD_TYPE.REMOVE, TType, TRoot> = {},
      @withContext()
      context?: RequestContextModel,
    ): Promise<ResourceOutputModel<RESOURCE_METHOD_TYPE.REMOVE, TType, TRoot>> {
      if (this._implementation.remove) {
        return this._implementation.remove(input, context);
      }
      throw new NotImplementedError(RESOURCE_METHOD_TYPE.REMOVE);
    }

    @withCondition(
      () => searchExists,
      () => [
        withAuthorizer({
          authorizer:
            authorizer?.default ?? authorizer?.read ?? authorizer?.[RESOURCE_METHOD_TYPE.SEARCH],
        }),
        withResourceOutput<RESOURCE_METHOD_TYPE.SEARCH, TType, TRoot>({
          access: access?.default ?? access?.read ?? access?.[RESOURCE_METHOD_TYPE.SEARCH],
          method: RESOURCE_METHOD_TYPE.SEARCH,
          name,
          Resource,
          RootResource,
          topic: (input) => `${name}.${input?.id}`,
        }),
      ],
    )
    async search(
      @withCondition(
        () => subscribeExists,
        () => withResourceInput({ method: RESOURCE_METHOD_TYPE.SEARCH, name, Resource }),
      )
      input?: ResourceInputModel<RESOURCE_METHOD_TYPE.SEARCH, TType, TRoot>,
      @withContext()
      context?: RequestContextModel,
    ): Promise<ResourceOutputModel<RESOURCE_METHOD_TYPE.SEARCH, TType, TRoot>> {
      if (this._implementation.search) {
        return this._implementation.search(input, context);
      }
      throw new NotImplementedError(RESOURCE_METHOD_TYPE.SEARCH);
    }

    @withCondition(
      () => subscribeExists,
      () => [
        withAuthorizer({
          authorizer:
            authorizer?.default ?? authorizer?.read ?? authorizer?.[RESOURCE_METHOD_TYPE.SUBSCRIBE],
        }),
        withResourceOutput<RESOURCE_METHOD_TYPE.SUBSCRIBE, TType, TRoot>({
          access: access?.default ?? access?.read ?? access?.[RESOURCE_METHOD_TYPE.SUBSCRIBE],
          method: RESOURCE_METHOD_TYPE.SUBSCRIBE,
          name,
          Resource,
          RootResource,
          topic: (input) => `${name}.${input?.id}`,
        }),
      ],
    )
    async subscribe(
      @withCondition(
        () => subscribeExists,
        () => withResourceInput({ method: RESOURCE_METHOD_TYPE.SUBSCRIBE, name, Resource }),
      )
      input?: ResourceInputModel<RESOURCE_METHOD_TYPE.SUBSCRIBE, TType, TRoot>,
      @withRoot()
      payload?: Partial<TType>,
      @withContext()
      context?: RequestContextModel,
    ): Promise<ResourceOutputModel<RESOURCE_METHOD_TYPE.SUBSCRIBE, TType, TRoot>> {
      if (this._implementation.subscribe) {
        return this._implementation.subscribe(input, payload, context);
      }
      throw new NotImplementedError(RESOURCE_METHOD_TYPE.SUBSCRIBE);
    }

    @withCondition(
      () => updateExists,
      () => [
        withAuthorizer({
          authorizer:
            authorizer?.default ?? authorizer?.write ?? authorizer?.[RESOURCE_METHOD_TYPE.UPDATE],
        }),
        withResourceOutput({
          access: access?.default ?? access?.write ?? access?.[RESOURCE_METHOD_TYPE.UPDATE],
          method: RESOURCE_METHOD_TYPE.UPDATE,
          name,
          Resource,
          RootResource,
        }),
      ],
    )
    async update(
      @withCondition(
        () => updateExists,
        () => withResourceInput({ method: RESOURCE_METHOD_TYPE.UPDATE, name, Resource }),
      )
      input: ResourceInputModel<RESOURCE_METHOD_TYPE.UPDATE, TType, TRoot> = {},
      @withContext()
      context?: RequestContextModel,
    ): Promise<ResourceOutputModel<RESOURCE_METHOD_TYPE.UPDATE, TType, TRoot>> {
      if (this._implementation.update) {
        return this._implementation.update(input, context);
      }
      throw new NotImplementedError(RESOURCE_METHOD_TYPE.UPDATE);
    }

    @withCondition(
      () => updateManyExists,
      () => [
        withAuthorizer({
          authorizer:
            authorizer?.default ??
            authorizer?.write ??
            authorizer?.[RESOURCE_METHOD_TYPE.UPDATE_MANY],
        }),
        withResourceOutput({
          access: access?.default ?? access?.write ?? access?.[RESOURCE_METHOD_TYPE.UPDATE_MANY],
          method: RESOURCE_METHOD_TYPE.UPDATE_MANY,
          name,
          Resource,
          RootResource,
        }),
      ],
    )
    async updateMany(
      @withCondition(
        () => updateManyExists,
        () => withResourceInput({ method: RESOURCE_METHOD_TYPE.UPDATE_MANY, name, Resource }),
      )
      input: ResourceInputModel<RESOURCE_METHOD_TYPE.UPDATE_MANY, TType, TRoot> = {},
      @withContext()
      context?: RequestContextModel,
    ): Promise<ResourceOutputModel<RESOURCE_METHOD_TYPE.UPDATE_MANY, TType, TRoot>> {
      if (this._implementation.updateMany) {
        return this._implementation.updateMany(input, context);
      }
      throw new NotImplementedError(RESOURCE_METHOD_TYPE.UPDATE_MANY);
    }
  }

  return ResourceResolver;
};
