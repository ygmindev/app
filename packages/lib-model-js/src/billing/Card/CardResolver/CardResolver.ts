import { withContainer } from '@lib/backend/core/utils/withContainer/withContainer';
import { withResolver } from '@lib/backend/http/utils/withResolver/withResolver';
import { createEmbeddedResourceResolver } from '@lib/backend/resource/utils/createEmbeddedResourceResolver/createEmbeddedResourceResolver';
import { CARD_RESOURCE_NAME } from '@lib/model/billing/Card/Card.constants';
import { Card } from '@lib/model/billing/Card/Card.entity';
import { type CardModel } from '@lib/model/billing/Card/Card.models';
import { CardImplementation } from '@lib/model/billing/Card/CardImplementation/CardImplementation';
import { type CardResolverModel } from '@lib/model/billing/Card/CardResolver/CardResolver.models';
import { User } from '@lib/model/user/User/User.entity';
import { type UserModel } from '@lib/model/user/User/User.models';

@withContainer()
@withResolver({ Resource: () => Card })
export class CardResolver
  extends createEmbeddedResourceResolver<CardModel, UserModel>({
    name: CARD_RESOURCE_NAME,
    Resource: () => Card,
    ResourceImplementation: CardImplementation,
    RootResource: () => User,
  })
  implements CardResolverModel {}
