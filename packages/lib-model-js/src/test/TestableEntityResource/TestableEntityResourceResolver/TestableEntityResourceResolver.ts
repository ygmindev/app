import { withContainer } from '@lib/backend/core/utils/withContainer/withContainer';
import { withResolver } from '@lib/backend/http/utils/withResolver/withResolver';
import { createEntityResourceResolver } from '@lib/backend/resource/utils/createEntityResourceResolver/createEntityResourceResolver';
import { TESTABLE_ENTITY_RESOURCE_NAME } from '@lib/model/test/TestableEntityResource/TestableEntityResource.constants';
import { TestableEntityResource } from '@lib/model/test/TestableEntityResource/TestableEntityResource.entity';
import { type TestableEntityResourceModel } from '@lib/model/test/TestableEntityResource/TestableEntityResource.models';
import { TestableEntityResourceImplementation } from '@lib/model/test/TestableEntityResource/TestableEntityResourceImplementation/TestableEntityResourceImplementation';
import { type TestableEntityResourceImplementationModel } from '@lib/model/test/TestableEntityResource/TestableEntityResourceImplementation/TestableEntityResourceImplementation.models';

@withContainer()
@withResolver({ Resource: () => TestableEntityResource })
export class TestableEntityResourceResolver
  extends createEntityResourceResolver<TestableEntityResourceModel>({
    name: TESTABLE_ENTITY_RESOURCE_NAME,
    Resource: () => TestableEntityResource,
    ResourceImplementation: TestableEntityResourceImplementation,
  })
  implements TestableEntityResourceImplementationModel {}
