import { type RequestContextModel } from '@lib/config/api/api.models';
import { type _GraphqlConfigModel } from '@lib/config/graphql/graphql.models';
import { type GraphqlQueryHttpParamsModel } from '@lib/shared/graphql/utils/graphqlQuery/graphqlQuery.models';

export type GraphqlQuerySchemaParamsModel<
  TResult,
  TParams,
  TName extends string = string,
> = GraphqlQueryHttpParamsModel<TResult, TParams, TName> & {
  context?: RequestContextModel;
  schema: _GraphqlConfigModel;
};

export type GraphqlQuerySchemaModel<TResult> = TResult | null;
