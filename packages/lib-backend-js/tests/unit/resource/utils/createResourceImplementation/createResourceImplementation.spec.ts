import { createResourceImplementation } from '@lib/backend/resource/utils/createResourceImplementation/createResourceImplementation';
import { testEmbeddedResourceImplementation } from '@lib/backend/test/utils/testEmbeddedResourceImplementation/testEmbeddedResourceImplementation';
import { TESTABLE_EMBEDDED_RESOURCE_SEED_DATA } from '@lib/model/test/TestableEmbeddedResource/TestableEmbeddedResource.fixtures';
import { TestableEmbeddedResourceImplementation } from '@lib/model/test/TestableEmbeddedResource/TestableEmbeddedResourceImplementation/TestableEmbeddedResourceImplementation';
import { Container } from '@lib/shared/core/utils/Container/Container';
import { withTest } from '@lib/shared/test/utils/withTest/withTest';

const { displayName } = withTest({ createResourceImplementation });

describe(displayName, () => {
  const [form] = TESTABLE_EMBEDDED_RESOURCE_SEED_DATA;
  void testEmbeddedResourceImplementation({
    form,
    getImplementation: () => Container.get(TestableEmbeddedResourceImplementation),
  });
});
