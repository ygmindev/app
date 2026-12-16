import { type UseResourceQueryHookParamsModel } from '@lib/frontend/resource/hooks/useResourceQuery/useResourceQuery.models';
import { type UseOwnResourceModel } from '@lib/frontend/user/hooks/useOwnResource/useOwnResource.models';
import { type CardModel } from '@lib/model/billing/Card/Card.models';
import { type UserModel } from '@lib/model/user/User/User.models';

export type UseCardResourceParamsModel = UseResourceQueryHookParamsModel<UserModel>;

export type UseCardResourceModel = UseOwnResourceModel<CardModel>;
