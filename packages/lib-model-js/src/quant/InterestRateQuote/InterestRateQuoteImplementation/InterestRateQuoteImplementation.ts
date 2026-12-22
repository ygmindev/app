import { withContainer } from '@lib/backend/core/utils/withContainer/withContainer';
import { createEntityResourceImplementation } from '@lib/backend/resource/utils/createEntityResourceImplementation/createEntityResourceImplementation';
import { INTEREST_RATE_QUOTE_RESOURCE_NAME } from '@lib/model/quant/InterestRateQuote/InterestRateQuote.constants';
import { InterestRateQuote } from '@lib/model/quant/InterestRateQuote/InterestRateQuote.entity';
import { type InterestRateQuoteModel } from '@lib/model/quant/InterestRateQuote/InterestRateQuote.models';
import { type InterestRateQuoteImplementationModel } from '@lib/model/quant/InterestRateQuote/InterestRateQuoteImplementation/InterestRateQuoteImplementation.models';

@withContainer()
export class InterestRateQuoteImplementation
  extends createEntityResourceImplementation<InterestRateQuoteModel>({
    name: INTEREST_RATE_QUOTE_RESOURCE_NAME,
    Resource: InterestRateQuote,
  })
  implements InterestRateQuoteImplementationModel {}
