import { withContainer } from '@lib/backend/core/utils/withContainer/withContainer';
import { withResolver } from '@lib/backend/http/utils/withResolver/withResolver';
import { createEntityResourceResolver } from '@lib/backend/resource/utils/createEntityResourceResolver/createEntityResourceResolver';
import { ORDER_RESOURCE_NAME } from '@lib/model/commerce/Order/Order.constants';
import { Order } from '@lib/model/commerce/Order/Order.entity';
import { type OrderModel } from '@lib/model/commerce/Order/Order.models';
import { OrderImplementation } from '@lib/model/commerce/Order/OrderImplementation/OrderImplementation';
import { type OrderResolverModel } from '@lib/model/commerce/Order/OrderResolver/OrderResolver.models';

@withContainer()
@withResolver({ Resource: () => Order })
export class OrderResolver
  extends createEntityResourceResolver<OrderModel>({
    name: ORDER_RESOURCE_NAME,
    Resource: () => Order,
    ResourceImplementation: OrderImplementation,
  })
  implements OrderResolverModel {}
