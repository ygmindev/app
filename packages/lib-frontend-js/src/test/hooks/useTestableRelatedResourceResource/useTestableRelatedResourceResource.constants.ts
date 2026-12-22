import { type TestableRelatedResourceModel } from '@lib/model/test/TestableRelatedResource/TestableRelatedResource.models';
import { type GraphqlQueryParamsFieldsModel } from '@lib/shared/graphql/utils/graphqlQuery/graphqlQuery.models';

export const TESTABLE_RELATED_RESOURCE_FIELDS = [
  '_id',
] satisfies GraphqlQueryParamsFieldsModel<TestableRelatedResourceModel>;
