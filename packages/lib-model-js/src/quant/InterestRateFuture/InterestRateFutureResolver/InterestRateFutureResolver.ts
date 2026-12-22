import { withContainer } from '@lib/backend/core/utils/withContainer/withContainer';
import { withResolver } from '@lib/backend/http/utils/withResolver/withResolver';
import { createEntityResourceResolver } from '@lib/backend/resource/utils/createEntityResourceResolver/createEntityResourceResolver';
import { InterestRateFuture } from '@lib/model/quant/InterestRateFuture/InterestRateFuture';
import { INTEREST_RATE_FUTURE_RESOURCE_NAME } from '@lib/model/quant/InterestRateFuture/InterestRateFuture.constants';
import { type InterestRateFutureModel } from '@lib/model/quant/InterestRateFuture/InterestRateFuture.models';
import { InterestRateFutureImplementation } from '@lib/model/quant/InterestRateFuture/InterestRateFutureImplementation/InterestRateFutureImplementation';
import { type InterestRateFutureResolverModel } from '@lib/model/quant/InterestRateFuture/InterestRateFutureResolver/InterestRateFutureResolver.models';

@withContainer()
@withResolver({ Resource: () => InterestRateFuture })
export class InterestRateFutureResolver
  extends createEntityResourceResolver<InterestRateFutureModel>({
    name: INTEREST_RATE_FUTURE_RESOURCE_NAME,
    Resource: () => InterestRateFuture,
    ResourceImplementation: InterestRateFutureImplementation,
  })
  implements InterestRateFutureResolverModel {}
