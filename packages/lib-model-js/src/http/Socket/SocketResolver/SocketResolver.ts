import { withContainer } from '@lib/backend/core/utils/withContainer/withContainer';
import { withResolver } from '@lib/backend/http/utils/withResolver/withResolver';
import { createEntityResourceResolver } from '@lib/backend/resource/utils/createEntityResourceResolver/createEntityResourceResolver';
import { SOCKET_RESOURCE_NAME } from '@lib/model/http/Socket/Socket.constants';
import { Socket } from '@lib/model/http/Socket/Socket.entity';
import { type SocketModel } from '@lib/model/http/Socket/Socket.models';
import { SocketImplementation } from '@lib/model/http/Socket/SocketImplementation/SocketImplementation';
import { type SocketResolverModel } from '@lib/model/http/Socket/SocketResolver/SocketResolver.models';

@withContainer()
@withResolver({ Resource: () => Socket })
export class SocketResolver
  extends createEntityResourceResolver<SocketModel>({
    name: SOCKET_RESOURCE_NAME,
    Resource: () => Socket,
    ResourceImplementation: SocketImplementation,
  })
  implements SocketResolverModel {}
