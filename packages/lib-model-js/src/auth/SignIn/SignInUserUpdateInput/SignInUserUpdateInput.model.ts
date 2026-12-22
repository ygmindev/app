import { type ResourceInputModel } from '@lib/model/resource/ResourceInput/ResourceInput.models';
import { type UserModel } from '@lib/model/user/User/User.models';
import { type RESOURCE_METHOD_TYPE } from '@lib/shared/resource/resource.models';

export type SignInUserUpdateInputModel = ResourceInputModel<RESOURCE_METHOD_TYPE.UPDATE, UserModel>;
