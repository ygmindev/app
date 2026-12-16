import { type TestEmbeddedResourceImplementationParamsModel } from '@lib/backend/test/utils/testEmbeddedResourceImplementation/testEmbeddedResourceImplementation.models';
import { testResourceImplementation } from '@lib/backend/test/utils/testResourceImplementation/testResourceImplementation';
import { TestableEntityResourceImplementation } from '@lib/model/test/TestableEntityResource/TestableEntityResourceImplementation/TestableEntityResourceImplementation';
import { Container } from '@lib/shared/core/utils/Container/Container';

export const testEmbeddedResourceImplementation = async ({
  form,
  getImplementation,
}: TestEmbeddedResourceImplementationParamsModel): Promise<void> =>
  testResourceImplementation({
    form,
    getImplementation,
    root: async () =>
      (await Container.get(TestableEntityResourceImplementation).getMany()).result?.items?.[0]?._id,
  });
