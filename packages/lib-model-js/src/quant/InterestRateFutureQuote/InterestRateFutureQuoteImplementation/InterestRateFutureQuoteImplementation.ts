import { withContainer } from '@lib/backend/core/utils/withContainer/withContainer';
import { createEntityResourceImplementation } from '@lib/backend/resource/utils/createEntityResourceImplementation/createEntityResourceImplementation';
import { INTEREST_RATE_FUTURE_QUOTE_RESOURCE_NAME } from '@lib/model/quant/InterestRateFutureQuote/InterestRateFutureQuote.constants';
import { InterestRateFutureQuote } from '@lib/model/quant/InterestRateFutureQuote/InterestRateFutureQuote.entity';
import { type InterestRateFutureQuoteModel } from '@lib/model/quant/InterestRateFutureQuote/InterestRateFutureQuote.models';
import { type InterestRateFutureQuoteImplementationModel } from '@lib/model/quant/InterestRateFutureQuote/InterestRateFutureQuoteImplementation/InterestRateFutureQuoteImplementation.models';

@withContainer()
export class InterestRateFutureQuoteImplementation
  extends createEntityResourceImplementation<InterestRateFutureQuoteModel>({
    name: INTEREST_RATE_FUTURE_QUOTE_RESOURCE_NAME,
    Resource: InterestRateFutureQuote,
  })
  implements InterestRateFutureQuoteImplementationModel {}
