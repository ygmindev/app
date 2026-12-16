import { type UseResourceModel } from '@lib/frontend/resource/hooks/useResource/useResource.models';
import { type TestableEntityResourceModel } from '@lib/model/test/TestableEntityResource/TestableEntityResource.models';
import { type TestableRelatedResourceModel } from '@lib/model/test/TestableRelatedResource/TestableRelatedResource.models';

export type UseTestableRelatedResourceResourceModel = UseResourceModel<
  TestableRelatedResourceModel,
  TestableEntityResourceModel
>;
