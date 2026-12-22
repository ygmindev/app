import { type InterestRateFutureModel } from '@lib/model/quant/InterestRateFuture/InterestRateFuture.models';
import { type GraphqlQueryParamsFieldsModel } from '@lib/shared/graphql/utils/graphqlQuery/graphqlQuery.models';

export const INTEREST_RATE_FUTURE_FIELDS = [
  '_id',
] satisfies GraphqlQueryParamsFieldsModel<InterestRateFutureModel>;
