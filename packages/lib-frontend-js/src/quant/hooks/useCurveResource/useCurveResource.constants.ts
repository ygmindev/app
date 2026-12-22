import { type CurveModel } from '@lib/model/quant/Curve/Curve.models';
import { type GraphqlQueryParamsFieldsModel } from '@lib/shared/graphql/utils/graphqlQuery/graphqlQuery.models';

export const CURVE_FIELDS = ['_id'] satisfies GraphqlQueryParamsFieldsModel<CurveModel>;
